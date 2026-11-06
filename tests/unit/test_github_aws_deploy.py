"""Guards for GitHub OIDC deploy wiring. No AWS calls, no credentials."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import bootstrap_github_deploy_role as bootstrap  # noqa: E402
import deploy_abw_connect_aws as deploy  # noqa: E402

SHA = "31a2392b2708fee37347d392e95b5039fb60e275"
TEMPLATE = (ROOT / "infra" / "github-oidc-deploy-role.yaml").read_text(encoding="utf-8")
CI = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
WF = (ROOT / ".github" / "workflows" / "deploy-production.yml").read_text(encoding="utf-8")


def test_template_is_least_privilege_and_environment_scoped():
    problems = bootstrap.template_ok(TEMPLATE)
    assert problems == []
    assert "abw-connect-github-deploy" in TEMPLATE
    assert "abw-connect-api" in TEMPLATE
    assert "d3ro9bqm96vlzx" in TEMPLATE
    assert "repo:${GitHubOrg}/${RepositoryName}:environment:${GitHubEnvironment}" in TEMPLATE
    assert "repo:${GitHubOrg}/${RepositoryName}:*" not in TEMPLATE
    assert "lambda:UpdateFunctionCode" in TEMPLATE
    assert "lambda:UpdateFunctionConfiguration" in TEMPLATE
    assert "dynamodb:*" in TEMPLATE and "bedrock:*" in TEMPLATE
    assert "AdministratorAccess" not in TEMPLATE
    assert "AWS_ACCESS_KEY_ID" not in TEMPLATE
    assert "AWS_SECRET_ACCESS_KEY" not in TEMPLATE
    assert "amplify:GetBranch" not in TEMPLATE
    assert "amplify:UpdateBranch" in TEMPLATE


def test_bootstrap_dry_run_makes_no_aws_calls():
    assert bootstrap.main([]) == 0
    assert bootstrap.main(["--apply"]) == 2  # --apply without --yes


def test_bootstrap_parser_has_no_credential_flags():
    src = ast.parse((SCRIPTS / "bootstrap_github_deploy_role.py").read_text(encoding="utf-8"))
    flags = [
        kw.arg
        for node in ast.walk(src)
        if isinstance(node, ast.Call)
        for kw in getattr(node, "keywords", [])
        if isinstance(kw.arg, str)
    ]
    assert "access_key" not in flags and "secret_key" not in flags
    args = bootstrap.parse_args([])
    assert args.role_name == "abw-connect-github-deploy"
    assert args.github_environment == "production"
    assert args.apply is False


def test_gating_dry_run_does_not_require_expected_or_tag():
    notes = deploy.evaluate_gating(
        apply=False,
        first_bootstrap=False,
        expected_source_commit="",
        actual_sha=SHA,
    )
    assert any("dry-run" in n for n in notes)


def test_gating_apply_requires_expected_unless_first_bootstrap():
    with pytest.raises(deploy.GatingError, match="expected_source_commit"):
        deploy.evaluate_gating(
            apply=True,
            first_bootstrap=False,
            expected_source_commit="",
            actual_sha=SHA,
        )
    notes = deploy.evaluate_gating(
        apply=True,
        first_bootstrap=True,
        expected_source_commit="",
        actual_sha=SHA,
    )
    assert any("first_bootstrap" in n for n in notes)


def test_gating_expected_sha_must_match_checkout():
    deploy.evaluate_gating(
        apply=True,
        first_bootstrap=False,
        expected_source_commit="31a2392",
        actual_sha=SHA,
    )
    with pytest.raises(deploy.GatingError, match="does not match"):
        deploy.evaluate_gating(
            apply=True,
            first_bootstrap=False,
            expected_source_commit="ad4808f26dfee3e22b765cdf164cd88d0ee22bef",
            actual_sha=SHA,
        )


def test_gate_only_cli_does_not_need_zips():
    assert (
        deploy.main(
            [
                "--gate-only",
                "--source-commit",
                SHA,
            ]
        )
        == 0
    )
    assert (
        deploy.main(
            [
                "--gate-only",
                "--apply",
                "--source-commit",
                SHA,
            ]
        )
        == 2
    )


def test_redact_url_drops_query():
    assert deploy.redact_url("https://s3.amazonaws.com/bucket/key?X-Amz-Signature=secret") == (
        "https://s3.amazonaws.com/bucket/key"
    )


def test_workflows_use_oidc_not_static_keys():
    for body in (CI, WF):
        assert "AWS_ACCESS_KEY_ID" not in body
        assert "AWS_SECRET_ACCESS_KEY" not in body
        assert "aws-access-key-id" not in body.lower()
    assert "python-version: \"3.13\"" in CI
    assert "python-version: \"3.13\"" in WF
    assert "environment: production" in WF
    assert "id-token: write" in WF
    assert "role-to-assume: ${{ secrets.AWS_DEPLOY_ROLE_ARN }}" in WF
    assert "update-function-configuration" not in WF.lower()
    assert "workflow_dispatch" in WF
    assert "pull_request" in CI
