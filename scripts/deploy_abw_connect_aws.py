#!/usr/bin/env python3
"""Deploy ABW Connect Lambda code + Amplify static zip, or plan a dry-run.

Default is dry-run (build artifacts already exist; this script does not package).
Apply updates Lambda function code only (environment preserved) and starts an
Amplify zip deployment for the existing app/branch (basic auth preserved).

No access keys are accepted. Apply uses the default boto3 credential chain
(GitHub OIDC in CI). This script never prints Lambda environment values,
Amplify basic-auth fields, or presigned upload URLs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

FUNCTION_NAME = "abw-connect-api"
AMPLIFY_APP_ID = "d3ro9bqm96vlzx"
AMPLIFY_BRANCH = "main"
DEFAULT_FRONTEND_URL = f"https://{AMPLIFY_BRANCH}.{AMPLIFY_APP_ID}.amplifyapp.com"
SOURCE_COMMIT_TAG = "abw:source-commit"
GIT_TAG_PREFIX = "aws-live/"
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")


class DeployError(SystemExit):
    pass


class GatingError(ValueError):
    pass


def normalize_sha(value: str | None) -> str:
    return (value or "").strip().lower()


def shas_match(expected: str, actual: str) -> bool:
    exp, act = normalize_sha(expected), normalize_sha(actual)
    if not exp or not act:
        return False
    if not SHA_RE.match(exp) or not SHA_RE.match(act):
        return False
    return act.startswith(exp) or exp.startswith(act)


def evaluate_gating(
    *,
    apply: bool,
    first_bootstrap: bool,
    expected_source_commit: str | None,
    actual_sha: str,
) -> list[str]:
    """Decide whether apply/dry-run may proceed.

    Dry-run never fails for a missing expected SHA or missing live tag.
    Apply requires expected_source_commit unless first_bootstrap is set.
    There is no live-tag baseline enforcement yet: an absent aws-live/* tag
    is observed, not a hard block.
    """
    notes: list[str] = []
    actual = normalize_sha(actual_sha)
    expected = normalize_sha(expected_source_commit)
    if not actual or not SHA_RE.match(actual):
        raise GatingError("actual_sha is required (full git commit)")
    if expected:
        if not SHA_RE.match(expected):
            raise GatingError("expected_source_commit is not a git SHA")
        if not shas_match(expected, actual):
            raise GatingError(
                f"expected_source_commit {expected} does not match checkout {actual}"
            )
        notes.append("expected_source_commit matches checkout SHA")
    elif apply and not first_bootstrap:
        raise GatingError(
            "apply requires expected_source_commit unless first_bootstrap is set"
        )
    elif apply and first_bootstrap:
        notes.append("first_bootstrap: apply allowed without expected_source_commit")
    else:
        notes.append("dry-run: expected_source_commit optional; not blocking")
    return notes


def redact_url(url: str) -> str:
    if not url:
        return ""
    return url.split("?", 1)[0]


def http_status(url: str, timeout: int = 30) -> int:
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"User-Agent": "abw-connect-deploy-smoke"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status)
    except urllib.error.HTTPError as e:
        return int(e.code)


def smoke_check(*, api_base_url: str, frontend_url: str) -> dict[str, int]:
    api = api_base_url.rstrip("/") + "/api/health"
    front = frontend_url.rstrip("/") + "/"
    backend = http_status(api)
    frontend = http_status(front)
    if backend != 200:
        raise DeployError(f"backend smoke expected 200, got {backend} for /api/health")
    if frontend != 401:
        raise DeployError(
            f"frontend smoke expected 401 (Amplify basic auth preserved), got {frontend}"
        )
    return {"backend": backend, "frontend": frontend}


def _boto(region: str):
    try:
        import boto3
    except ImportError as e:  # pragma: no cover
        raise DeployError("boto3 is required for --apply") from e
    session = boto3.session.Session(region_name=region)
    return session.client("lambda"), session.client("amplify")


def observe_lambda(lambda_client, function_name: str) -> dict:
    cfg = lambda_client.get_function_configuration(FunctionName=function_name)
    env = (cfg.get("Environment") or {}).get("Variables") or {}
    tags = {}
    try:
        fn = lambda_client.get_function(FunctionName=function_name)
        tags = lambda_client.list_tags(Resource=fn["Configuration"]["FunctionArn"]).get("Tags") or {}
    except Exception:
        tags = {}
    return {
        "runtime": cfg.get("Runtime"),
        "code_sha256": cfg.get("CodeSha256"),
        "env_key_count": len(env),
        "env_key_fingerprint": hashlib.sha256(
            (",".join(sorted(env))).encode("utf-8")
        ).hexdigest()[:12],
        "source_commit": tags.get(SOURCE_COMMIT_TAG, ""),
        "function_arn": cfg.get("FunctionArn", ""),
    }


def update_lambda_code(lambda_client, function_name: str, zip_path: Path, source_commit: str) -> dict:
    before = observe_lambda(lambda_client, function_name)
    if before["runtime"] and before["runtime"] != "python3.13":
        print(
            f"warning: live runtime is {before['runtime']}, expected python3.13; "
            "not changing configuration",
            file=sys.stderr,
        )
    data = zip_path.read_bytes()
    lambda_client.update_function_code(FunctionName=function_name, ZipFile=data, Publish=False)
    waiter = lambda_client.get_waiter("function_updated")
    waiter.wait(FunctionName=function_name)
    after = observe_lambda(lambda_client, function_name)
    if after["env_key_fingerprint"] != before["env_key_fingerprint"]:
        raise DeployError("Lambda environment keys changed; aborting (env must be preserved)")
    if after["function_arn"]:
        lambda_client.tag_resource(
            Resource=after["function_arn"],
            Tags={SOURCE_COMMIT_TAG: source_commit, "abw:deployed-from": "github-actions"},
        )
        after["source_commit"] = source_commit
    after["observed_before_source_commit"] = before.get("source_commit") or ""
    after["code_sha256_before"] = before.get("code_sha256")
    return after


def deploy_amplify_zip(amplify_client, app_id: str, branch: str, zip_path: Path) -> str:
    created = amplify_client.create_deployment(appId=app_id, branchName=branch)
    job_id = created["jobId"]
    upload_url = created["zipUploadUrl"]
    data = zip_path.read_bytes()
    req = urllib.request.Request(
        upload_url,
        data=data,
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            if int(resp.status) >= 400:
                raise DeployError(f"Amplify zip upload failed: HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        raise DeployError(f"Amplify zip upload failed: HTTP {e.code}") from e
    amplify_client.start_deployment(appId=app_id, branchName=branch, jobId=job_id)
    deadline = time.time() + 600
    while time.time() < deadline:
        job = amplify_client.get_job(appId=app_id, branchName=branch, jobId=job_id)
        summary = (job.get("job") or {}).get("summary") or {}
        status = (summary.get("status") or "").upper()
        if status in {"SUCCEED", "SUCCESS"}:
            return job_id
        if status in {"FAILED", "CANCELLED", "CANCELING"}:
            raise DeployError(f"Amplify job {job_id} {status}")
        time.sleep(5)
    raise DeployError(f"Amplify job {job_id} timed out")


def git_tag_live(sha: str) -> str:
    tag = f"{GIT_TAG_PREFIX}{sha}"
    return tag


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply", action="store_true", help="Update live Lambda/Amplify. Default: dry-run.")
    p.add_argument(
        "--gate-only",
        action="store_true",
        help="Evaluate SHA gating and exit. Never calls AWS.",
    )
    p.add_argument("--first-bootstrap", action="store_true")
    p.add_argument("--expected-source-commit", default="")
    p.add_argument("--source-commit", required=True, help="Git SHA being built/deployed.")
    p.add_argument("--lambda-zip", default="")
    p.add_argument("--frontend-zip", default="")
    p.add_argument("--function-name", default=FUNCTION_NAME)
    p.add_argument("--amplify-app-id", default=AMPLIFY_APP_ID)
    p.add_argument("--amplify-branch", default=AMPLIFY_BRANCH)
    p.add_argument("--api-base-url", default=os.environ.get("ABW_API_BASE_URL", ""))
    p.add_argument("--frontend-url", default=os.environ.get("ABW_FRONTEND_URL", DEFAULT_FRONTEND_URL))
    p.add_argument("--region", default=os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1")))
    p.add_argument("--skip-smoke", action="store_true", help=argparse.SUPPRESS)
    return p.parse_args(argv)


def _require_zip(path: str, label: str) -> Path:
    p = Path(path)
    if not path or not p.is_file():
        raise DeployError(f"missing {label} zip: {path or '(empty)'}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        notes = evaluate_gating(
            apply=args.apply,
            first_bootstrap=args.first_bootstrap,
            expected_source_commit=args.expected_source_commit,
            actual_sha=args.source_commit,
        )
    except GatingError as e:
        print(f"gating failed: {e}", file=sys.stderr)
        return 2

    summary = {
        "mode": "apply" if args.apply else "dry-run",
        "source_commit": normalize_sha(args.source_commit),
        "function_name": args.function_name,
        "amplify_app_id": args.amplify_app_id,
        "amplify_branch": args.amplify_branch,
        "runtime_expected": "python3.13",
        "gating": notes,
        "live_baseline_enforced": False,
    }
    if args.gate_only:
        summary["mode"] = "gate-only"
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0
    if not args.apply:
        for label, raw in (("lambda", args.lambda_zip), ("frontend", args.frontend_zip)):
            if raw:
                p = Path(raw)
                summary[f"{label}_zip_bytes"] = p.stat().st_size if p.is_file() else None
        print(json.dumps(summary, indent=2, sort_keys=True))
        print("dry-run: no AWS mutations, no smoke against production.")
        return 0

    lambda_zip = _require_zip(args.lambda_zip, "lambda")
    frontend_zip = _require_zip(args.frontend_zip, "frontend")
    if not args.api_base_url:
        raise DeployError("apply requires --api-base-url or ABW_API_BASE_URL (frontend build + backend smoke)")

    lambda_client, amplify_client = _boto(args.region)
    observed = observe_lambda(lambda_client, args.function_name)
    summary["observed_live_source_commit"] = observed.get("source_commit") or ""
    summary["observed_runtime"] = observed.get("runtime")
    summary["observed_env_key_count"] = observed.get("env_key_count")
    if not summary["observed_live_source_commit"]:
        summary["gating"].append(
            "no Lambda abw:source-commit tag yet; not blocking (no baseline enforcement)"
        )

    lambda_after = update_lambda_code(
        lambda_client, args.function_name, lambda_zip, normalize_sha(args.source_commit)
    )
    summary["lambda_runtime"] = lambda_after.get("runtime")
    summary["lambda_env_keys_unchanged"] = True
    summary["lambda_code_sha256"] = lambda_after.get("code_sha256")

    job_id = deploy_amplify_zip(
        amplify_client, args.amplify_app_id, args.amplify_branch, frontend_zip
    )
    summary["amplify_job_id"] = job_id
    summary["frontend_url"] = args.frontend_url
    # Do not print upload URLs or branch auth settings.

    if not args.skip_smoke:
        smoke = smoke_check(api_base_url=args.api_base_url, frontend_url=args.frontend_url)
        summary["smoke"] = smoke

    summary["git_tag"] = git_tag_live(normalize_sha(args.source_commit))
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
