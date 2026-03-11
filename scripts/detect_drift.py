#!/usr/bin/env python3
"""
Compare live AWS WAFv2 Web ACL configuration to a baseline (JSON file) or Terraform state.
Use this to detect configuration drift when someone changes WAF in the console.

Usage:
  # Export current config as baseline (first time or after intentional change):
  python detect_drift.py --export-baseline --web-acl-name my-cms-waf --scope REGIONAL --region us-east-1

  # Check for drift against baseline:
  python detect_drift.py --baseline baseline/my-cms-waf.json --web-acl-name my-cms-waf --scope REGIONAL --region us-east-1

  # List Web ACLs in a region (to find name/scope):
  python detect_drift.py --list --scope REGIONAL --region us-east-1
"""

import argparse
import json
import sys
from typing import Any

import boto3


def get_client(region: str):
    return boto3.client("wafv2", region_name=region)


def get_web_acl(client, name: str, scope: str, id_: str | None = None) -> dict | None:
    """Fetch Web ACL by name (and optional ID) in the given scope."""
    if id_:
        resp = client.get_web_acl(Scope=scope, Id=id_, Name=name)
        return resp.get("WebACL")
    # List and find by name
    paginator = client.get_paginator("list_web_acls")
    for page in paginator.paginate(Scope=scope):
        for acl in page.get("WebACLs", []):
            if acl.get("Name") == name:
                return client.get_web_acl(
                    Scope=scope, Id=acl["Id"], Name=acl["Name"]
                ).get("WebACL")
    return None


def list_web_acls(client, scope: str) -> list[dict]:
    out = []
    paginator = client.get_paginator("list_web_acls")
    for page in paginator.paginate(Scope=scope):
        out.extend(page.get("WebACLs", []))
    return out


def normalize_for_compare(acl: dict) -> dict:
    """Produce a comparable snapshot: rules (name, priority), default action, visibility."""
    if not acl:
        return {}
    rules = []
    for r in acl.get("Rules", []):
        rules.append({
            "Name": r.get("Name"),
            "Priority": r.get("Priority"),
            "Action": _rule_action_summary(r),
        })
    rules.sort(key=lambda x: (x["Priority"], x["Name"] or ""))
    return {
        "Name": acl.get("Name"),
        "Id": acl.get("Id"),
        "DefaultAction": acl.get("DefaultAction"),
        "Rules": rules,
        "VisibilityConfig": acl.get("VisibilityConfig"),
    }


def _rule_action_summary(rule: dict) -> str:
    a = rule.get("Action") or rule.get("OverrideAction") or {}
    if "allow" in a:
        return "allow"
    if "block" in a:
        return "block"
    if "count" in a:
        return "count"
    if "none" in a:
        return "none"
    return "unknown"


def diff(baseline: dict, current: dict) -> list[str]:
    """Return list of human-readable drift messages."""
    issues = []
    if baseline.get("Name") != current.get("Name"):
        issues.append("Web ACL name mismatch")
    if json.dumps(baseline.get("DefaultAction"), sort_keys=True) != json.dumps(
        current.get("DefaultAction"), sort_keys=True
    ):
        issues.append("DefaultAction differs from baseline")
    bl_rules = {(r["Name"], r["Priority"]): r for r in baseline.get("Rules", [])}
    cur_rules = {(r["Name"], r["Priority"]): r for r in current.get("Rules", [])}
    for key in set(bl_rules) | set(cur_rules):
        if key not in cur_rules:
            issues.append(f"Rule missing in current: Name={key[0]}, Priority={key[1]}")
        elif key not in bl_rules:
            issues.append(f"Extra rule in current: Name={key[0]}, Priority={key[1]}")
        else:
            if bl_rules[key].get("Action") != cur_rules[key].get("Action"):
                issues.append(
                    f"Rule action changed: Name={key[0]} (baseline={bl_rules[key].get('Action')}, current={cur_rules[key].get('Action')})"
                )
    return issues


def main() -> int:
    ap = argparse.ArgumentParser(description="Detect AWS WAF configuration drift")
    ap.add_argument("--region", default="us-east-1", help="AWS region (e.g. us-east-1)")
    ap.add_argument("--scope", default="REGIONAL", choices=["REGIONAL", "CLOUDFRONT"])
    ap.add_argument("--web-acl-name", help="Web ACL name to check")
    ap.add_argument("--web-acl-id", help="Web ACL ID (optional, if name is ambiguous)")
    ap.add_argument("--baseline", help="Path to baseline JSON (from --export-baseline)")
    ap.add_argument("--export-baseline", action="store_true", help="Export current config as baseline JSON to stdout")
    ap.add_argument("--list", action="store_true", help="List Web ACLs in scope/region")
    args = ap.parse_args()

    client = get_client(args.region)

    if args.list:
        acls = list_web_acls(client, args.scope)
        print(json.dumps([{"Name": a["Name"], "Id": a["Id"]} for a in acls], indent=2))
        return 0

    if not args.web_acl_name:
        print("Error: --web-acl-name required unless --list", file=sys.stderr)
        return 1

    acl = get_web_acl(client, args.web_acl_name, args.scope, args.web_acl_id)
    if not acl:
        print(f"Error: Web ACL '{args.web_acl_name}' not found (scope={args.scope})", file=sys.stderr)
        return 1

    current_norm = normalize_for_compare(acl)

    if args.export_baseline:
        print(json.dumps(current_norm, indent=2))
        return 0

    if not args.baseline:
        print("Error: provide --baseline to check drift, or --export-baseline to create one", file=sys.stderr)
        return 1

    with open(args.baseline) as f:
        baseline_norm = normalize_for_compare(json.load(f))

    issues = diff(baseline_norm, current_norm)
    if not issues:
        print("No drift detected.")
        return 0
    print("Drift detected:")
    for i in issues:
        print("  -", i)
    return 2


if __name__ == "__main__":
    sys.exit(main())
