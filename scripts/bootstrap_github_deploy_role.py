#!/usr/bin/env python3
"""One-time CloudFormation bootstrap for the GitHub Actions OIDC deploy role.

Default is dry-run: print the intended CreateStack call and exit. No AWS APIs
are called unless you pass both --apply and --yes.

Uses the default boto3 credential chain (environment, shared config, or instance
role). This script does not accept access keys, secret keys, session tokens, or
role ARNs on the command line.

Do not run --apply until the owner explicitly approves live IAM creation.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = REPO / "infra" / "github-oidc-deploy-role.yaml"

DEFAULTS = {
    "stack_name": "abw-connect-github-deploy",
    "role_name": "abw-connect-github-deploy",
    "github_org": "DotBion",
    "repository_name": "abw-connect",
    "github_environment": "production",
    "lambda_function_name": "abw-connect-api",
    "amplify_app_id": "d3ro9bqm96vlzx",
    "amplify_branch_name": "main",
    "region": "us-east-1",
}

GITHUB_OIDC_URL = "https://token.actions.githubusercontent.com"


class BootstrapError(SystemExit):
    pass


def load_template() -> str:
    if not TEMPLATE_PATH.is_file():
        raise BootstrapError(f"missing template: {TEMPLATE_PATH}")
    return TEMPLATE_PATH.read_text(encoding="utf-8")


def template_ok(body: str) -> list[str]:
    """Cheap static checks so CI can refuse a dangerous template without PyYAML."""
    problems = []
    if "AdministratorAccess" in body:
        problems.append("template must not attach AdministratorAccess")
    if "AWS_ACCESS_KEY" in body or "SecretAccessKey" in body:
        problems.append("template must not mention long-lived access keys")
    if "sts:AssumeRoleWithWebIdentity" not in body:
        problems.append("template must trust GitHub via AssumeRoleWithWebIdentity")
    if "repo:${GitHubOrg}/${RepositoryName}:environment:${GitHubEnvironment}" not in body:
        problems.append("trust sub must be repo/org/environment, not a wildcard")
    if "repo:${GitHubOrg}/${RepositoryName}:*" in body:
        problems.append("trust sub must not use repo wildcard")
    if "lambda:UpdateFunctionCode" not in body:
        problems.append("template must allow lambda:UpdateFunctionCode")
    if "lambda:UpdateFunctionConfiguration" not in body:
        problems.append("template must deny lambda:UpdateFunctionConfiguration")
    if "dynamodb:*" not in body:
        problems.append("template must deny DynamoDB (KB/data plane out of scope)")
    return problems


def cfn_parameters(
    *,
    role_name: str,
    github_org: str,
    repository_name: str,
    github_environment: str,
    lambda_function_name: str,
    amplify_app_id: str,
    amplify_branch_name: str,
    create_oidc_provider: bool,
    oidc_provider_arn: str,
) -> list[dict[str, str]]:
    return [
        {"ParameterKey": "GitHubOrg", "ParameterValue": github_org},
        {"ParameterKey": "RepositoryName", "ParameterValue": repository_name},
        {"ParameterKey": "GitHubEnvironment", "ParameterValue": github_environment},
        {"ParameterKey": "RoleName", "ParameterValue": role_name},
        {"ParameterKey": "LambdaFunctionName", "ParameterValue": lambda_function_name},
        {"ParameterKey": "AmplifyAppId", "ParameterValue": amplify_app_id},
        {"ParameterKey": "AmplifyBranchName", "ParameterValue": amplify_branch_name},
        {
            "ParameterKey": "CreateOIDCProvider",
            "ParameterValue": "true" if create_oidc_provider else "false",
        },
        {"ParameterKey": "OIDCProviderArn", "ParameterValue": oidc_provider_arn},
    ]


def _iam_and_cfn(region: str):
    try:
        import boto3
    except ImportError as e:  # pragma: no cover
        raise BootstrapError("boto3 is required for --apply (pip install -r backend/requirements.txt)") from e
    session = boto3.session.Session(region_name=region)
    return session.client("iam"), session.client("cloudformation")


def existing_github_oidc_arn(iam) -> str | None:
    marker = None
    while True:
        kwargs = {} if marker is None else {"Marker": marker}
        resp = iam.list_open_id_connect_providers(**kwargs)
        for item in resp.get("OpenIDConnectProviderList") or []:
            arn = item.get("Arn") or ""
            if arn.endswith("oidc-provider/token.actions.githubusercontent.com"):
                return arn
        if not resp.get("IsTruncated"):
            return None
        marker = resp.get("Marker")


def find_stack(cfn, name: str) -> dict | None:
    try:
        resp = cfn.describe_stacks(StackName=name)
    except Exception as e:
        code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
        if code in {"ValidationError", "ResourceNotFoundException"}:
            return None
        # CloudFormation uses ValidationError when the stack does not exist.
        if "does not exist" in str(e):
            return None
        raise
    stacks = resp.get("Stacks") or []
    return stacks[0] if stacks else None


def stack_outputs(stack: dict) -> dict[str, str]:
    return {o["OutputKey"]: o["OutputValue"] for o in stack.get("Outputs") or [] if "OutputKey" in o}


def plan_text(args, *, create_oidc: bool, oidc_arn: str, stack_exists: bool) -> str:
    trusted = f"repo:{args.github_org}/{args.repository_name}:environment:{args.github_environment}"
    lines = [
        "ABW Connect GitHub OIDC bootstrap (CloudFormation)",
        f"  stack_name:           {args.stack_name}",
        f"  role_name:            {args.role_name}",
        f"  region:               {args.region}",
        f"  template:             {TEMPLATE_PATH}",
        f"  trusted sub:          {trusted}",
        f"  lambda:               {args.lambda_function_name} (UpdateFunctionCode only)",
        f"  amplify:              {args.amplify_app_id} branch {args.amplify_branch_name}",
        f"  create_oidc_provider: {create_oidc}",
        f"  existing_oidc_arn:    {oidc_arn or '(none detected / dry-run)'}",
        f"  stack_already_exists: {stack_exists}",
        f"  apply:                {args.apply}",
        "  credentials:          default boto3 chain only (no keys on argv)",
        "  not in scope:         DynamoDB, Bedrock KB, CORS, Lambda env, Amplify basic auth",
    ]
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stack-name", default=DEFAULTS["stack_name"])
    p.add_argument("--role-name", default=DEFAULTS["role_name"])
    p.add_argument("--github-org", default=DEFAULTS["github_org"])
    p.add_argument("--repository-name", default=DEFAULTS["repository_name"])
    p.add_argument("--github-environment", default=DEFAULTS["github_environment"])
    p.add_argument("--lambda-function-name", default=DEFAULTS["lambda_function_name"])
    p.add_argument("--amplify-app-id", default=DEFAULTS["amplify_app_id"])
    p.add_argument("--amplify-branch-name", default=DEFAULTS["amplify_branch_name"])
    p.add_argument("--region", default=DEFAULTS["region"])
    p.add_argument(
        "--oidc-provider-arn",
        default="",
        help="Use an existing GitHub OIDC provider instead of creating one.",
    )
    p.add_argument(
        "--apply",
        action="store_true",
        help="Create the CloudFormation stack. Requires --yes. Default is dry-run.",
    )
    p.add_argument(
        "--yes",
        action="store_true",
        help="Required with --apply to confirm live IAM creation.",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    body = load_template()
    problems = template_ok(body)
    if problems:
        print("template checks failed:", file=sys.stderr)
        for item in problems:
            print(f"  - {item}", file=sys.stderr)
        return 2

    if args.apply and not args.yes:
        print("--apply requires --yes (refusing live IAM create)", file=sys.stderr)
        return 2

    create_oidc = not bool(args.oidc_provider_arn)
    oidc_arn = args.oidc_provider_arn
    stack = None

    if args.apply:
        iam, cfn = _iam_and_cfn(args.region)
        existing = existing_github_oidc_arn(iam)
        if existing:
            create_oidc = False
            oidc_arn = existing
        elif not create_oidc and not oidc_arn:
            print("no GitHub OIDC provider in this account; omit --oidc-provider-arn to create one", file=sys.stderr)
            return 2
        if not create_oidc and not oidc_arn:
            print("CreateOIDCProvider=false needs an OIDC provider ARN", file=sys.stderr)
            return 2
        stack = find_stack(cfn, args.stack_name)
        print(plan_text(args, create_oidc=create_oidc, oidc_arn=oidc_arn, stack_exists=bool(stack)))
        if stack:
            outputs = stack_outputs(stack)
            print("stack already exists; not updating. outputs:")
            print(json.dumps(outputs, indent=2, sort_keys=True))
            print("Set GitHub Environment secret AWS_DEPLOY_ROLE_ARN to DeployRoleArn.")
            return 0
        params = cfn_parameters(
            role_name=args.role_name,
            github_org=args.github_org,
            repository_name=args.repository_name,
            github_environment=args.github_environment,
            lambda_function_name=args.lambda_function_name,
            amplify_app_id=args.amplify_app_id,
            amplify_branch_name=args.amplify_branch_name,
            create_oidc_provider=create_oidc,
            oidc_provider_arn=oidc_arn,
        )
        cfn.create_stack(
            StackName=args.stack_name,
            TemplateBody=body,
            Parameters=params,
            Capabilities=["CAPABILITY_NAMED_IAM"],
            Tags=[
                {"Key": "Application", "Value": "abw-connect"},
                {"Key": "Purpose", "Value": "github-actions-oidc-deploy"},
            ],
        )
        print(f"CreateStack started for {args.stack_name}. Waiting...")
        waiter = cfn.get_waiter("stack_create_complete")
        waiter.wait(StackName=args.stack_name)
        stack = find_stack(cfn, args.stack_name) or {}
        outputs = stack_outputs(stack)
        print("stack create complete. outputs:")
        print(json.dumps(outputs, indent=2, sort_keys=True))
        print("Set GitHub Environment secret AWS_DEPLOY_ROLE_ARN to DeployRoleArn.")
        print("Do not store AWS access keys in GitHub.")
        return 0

    print(plan_text(args, create_oidc=create_oidc, oidc_arn=oidc_arn, stack_exists=False))
    print("dry-run: no AWS API calls made. Re-run with --apply --yes after explicit approval.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
