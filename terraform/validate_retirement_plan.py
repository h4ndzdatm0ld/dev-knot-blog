#!/usr/bin/env python3
"""Offline validation of a reviewed Dev-Knot Terraform destroy plan.
No credentials, provider calls, Terraform subprocesses or writes.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HOSTING = {
    "aws_amplify_app.dev-knot-app",
    "aws_amplify_branch.main",
    "aws_amplify_branch.develop",
    "aws_amplify_webhook.main",
    "aws_amplify_webhook.DEVELOPMENT",
    "aws_amplify_domain_association.dev-knot",
}
DNS = {
    "aws_acm_certificate.blog",
    "aws_acm_certificate.https-blog",
    "aws_acm_certificate_validation.blog_cert",
    "aws_route53_zone.primary",
}
CERT_RECORD = re.compile(r'aws_route53_record[.]blog_cert\["[^"\r\n]+"\]')


class Rejected(ValueError):
    pass


def known_address(address):
    return address in HOSTING or address in DNS or CERT_RECORD.fullmatch(address)


def validate(plan, state, account, scope, dns_approved=False):
    if not re.fullmatch(r"[0-9]{12}", account):
        raise Rejected("Independently verified account ID is required")
    if scope not in {"hosting", "full"}:
        raise Rejected("Invalid retirement scope")
    if scope == "full" and not dns_approved:
        raise Rejected("Full scope requires separate DNS/mail and URL approval")
    if not state or any(not known_address(a) for a in state):
        raise Rejected("Empty or out-of-scope state inventory")
    if len(state) != len(set(state)):
        raise Rejected("Duplicate state address")
    if not str(plan.get("format_version", "")).startswith("1."):
        raise Rejected("Unsupported Terraform JSON plan format")
    if plan.get("errored") or plan.get("resource_drift") or plan.get("deferred_changes"):
        raise Rejected("Errored, drifted or deferred plan")
    # A deliberately targeted hosting plan can be marked incomplete because
    # retained DNS resources are excluded. A full destroy may not be.
    if scope == "full" and plan.get("complete") is False:
        raise Rejected("Incomplete full destroy plan")
    if plan.get("variables", {}).get("retirement_expected_account_id", {}).get("value") != account:
        raise Rejected("Missing or mismatched provider account guard")
    providers = plan.get("configuration", {}).get("provider_config", {})
    refs = providers.get("aws", {}).get("expressions", {}).get("allowed_account_ids", {}).get("references", [])
    if "var.retirement_expected_account_id" not in refs:
        raise Rejected("Plan does not prove the AWS provider uses the account guard")
    expected = set(state) if scope == "full" else set(state) & HOSTING
    if not expected:
        raise Rejected("No in-scope managed resources to destroy")
    seen = set()
    deletes = set()
    changes = plan.get("resource_changes")
    if not isinstance(changes, list):
        raise Rejected("Missing resource changes")
    for resource in changes:
        address = resource.get("address")
        actions = resource.get("change", {}).get("actions")
        if resource.get("mode") != "managed" or address not in state:
            raise Rejected("Unexpected resource in plan")
        if address in seen:
            raise Rejected("Duplicate resource in plan")
        seen.add(address)
        if resource.get("deposed") or resource.get("previous_address"):
            raise Rejected("Deposed or moved resource requires separate review")
        if actions == ["delete"]:
            deletes.add(address)
        elif actions != ["no-op"]:
            raise Rejected("Plan includes create, update, replace or unknown action")
    if deletes != expected:
        raise Rejected("Delete set does not exactly match approved state scope")
    return len(deletes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan-json", type=Path, required=True)
    parser.add_argument("--state-addresses", type=Path, required=True)
    parser.add_argument("--expected-account-id", required=True)
    parser.add_argument("--scope", choices=("hosting", "full"), required=True)
    parser.add_argument("--dns-approved", action="store_true",
                        help="Only after separately approved DNS/mail/redirect transition")
    args = parser.parse_args()
    try:
        payload = args.plan_json.read_bytes()
        state = args.state_addresses.read_text().splitlines()
        count = validate(json.loads(payload), state, args.expected_account_id,
                         args.scope, args.dns_approved)
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        print("REJECTED: invalid or unexpected retirement plan; review privately", file=sys.stderr)
        return 1
    print(f"Verified {count} approved {args.scope} deletions; JSON SHA256 {hashlib.sha256(payload).hexdigest()}")
    print("This is only a plan check, not approval or execution.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
