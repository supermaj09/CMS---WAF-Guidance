#!/usr/bin/env python3
"""
Find AWS WAFv2 resources that are not referenced by any Web ACL in the account/region.
These are candidates for cleanup to avoid clutter and accidental reuse.

Scopes:
  - Rule groups (managed and custom): listed in account; referenced by Web ACL rules.
  - IP sets: referenced by rules or rule groups.
  - Regex sets: referenced by rules or rule groups.

This script focuses on rule groups and IP sets that are never used by any Web ACL
in the given scope (REGIONAL or CLOUDFRONT). It does not delete anything by default.

Usage:
  python find_orphaned_resources.py --scope REGIONAL --region us-east-1
  python find_orphaned_resources.py --scope REGIONAL --region us-east-1 --output json
"""

import argparse
import json
import sys
from typing import Any

import boto3


def get_client(region: str):
    return boto3.client("wafv2", region_name=region)


def list_web_acls(client, scope: str) -> list[dict]:
    out = []
    paginator = client.get_paginator("list_web_acls")
    for page in paginator.paginate(Scope=scope):
        out.extend(page.get("WebACLs", []))
    return out


def get_web_acl_full(client, scope: str, acl_id: str, name: str) -> dict:
    return client.get_web_acl(Scope=scope, Id=acl_id, Name=name).get("WebACL", {})


def referenced_rule_group_arns(acl: dict, scope: str, region: str, account_id: str) -> set[str]:
    """Extract rule group ARNs referenced in this Web ACL."""
    refs = set()
    # Regional rule groups: Arn like arn:aws:wafv2:region:account:regional/rulegroup/name/id
    for rule in acl.get("Rules", []):
        stmt = rule.get("Statement", {})
        if "RuleGroupReferenceStatement" in stmt:
            arn = stmt["RuleGroupReferenceStatement"].get("ARN")
            if arn:
                refs.add(arn)
        if "ManagedRuleGroupStatement" in stmt:
            # Managed groups are referenced by vendor/name; we don't list them as "ours"
            pass
    return refs


def referenced_ip_set_ids(acl: dict) -> set[str]:
    """Extract IP set IDs referenced in this Web ACL (nested in rules)."""
    ids = set()
    for rule in acl.get("Rules", []):
        stmt = rule.get("Statement", {})
        _collect_ip_set_ids(stmt, ids)
    return ids


def _collect_ip_set_ids(obj: dict, ids: set[str]) -> None:
    if isinstance(obj, dict):
        if "IPSetReferenceStatement" in obj:
            arn = obj["IPSetReferenceStatement"].get("ARN")
            if arn:
                # ARN format: .../ipset/name/id  -> we can use ARN as the ref
                ids.add(arn)
        for v in obj.values():
            _collect_ip_set_ids(v, ids)
    elif isinstance(obj, list):
        for i in obj:
            _collect_ip_set_ids(i, ids)


def list_rule_groups(client, scope: str) -> list[dict]:
    out = []
    paginator = client.get_paginator("list_rule_groups")
    for page in paginator.paginate(Scope=scope):
        out.extend(page.get("RuleGroups", []))
    return out


def list_ip_sets(client, scope: str) -> list[dict]:
    out = []
    paginator = client.get_paginator("list_ip_sets")
    for page in paginator.paginate(Scope=scope):
        out.extend(page.get("IPSets", []))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Find orphaned AWS WAFv2 resources")
    ap.add_argument("--region", default="us-east-1")
    ap.add_argument("--scope", default="REGIONAL", choices=["REGIONAL", "CLOUDFRONT"])
    ap.add_argument("--output", choices=["text", "json"], default="text")
    args = ap.parse_args()

    client = get_client(args.region)
    sts = boto3.client("sts")
    account_id = sts.get_caller_identity()["Account"]

    # Gather all Web ACLs and their referenced ARNs/IDs
    acls = list_web_acls(client, args.scope)
    all_rule_group_arns: set[str] = set()
    all_ip_set_arns: set[str] = set()
    for acl in acls:
        full = get_web_acl_full(client, args.scope, acl["Id"], acl["Name"])
        all_rule_group_arns |= referenced_rule_group_arns(full, args.scope, args.region, account_id)
        all_ip_set_arns |= referenced_ip_set_ids(full)

    # List all rule groups and IP sets in the account (this scope)
    rule_groups = list_rule_groups(client, args.scope)
    ip_sets = list_ip_sets(client, args.scope)

    # Rule groups: we have ARN from list_rule_groups? Actually list_rule_groups returns Name, Id.
    # We need ARN for comparison. ARN = arn:aws:wafv2:region:account:regional/rulegroup/name/id
    region_scope = "regional" if args.scope == "REGIONAL" else "global"
    orphaned_rule_groups = []
    for rg in rule_groups:
        arn = f"arn:aws:wafv2:{args.region}:{account_id}:{region_scope}/rulegroup/{rg['Name']}/{rg['Id']}"
        if arn not in all_rule_group_arns:
            orphaned_rule_groups.append({"Name": rg["Name"], "Id": rg["Id"], "ARN": arn})

    orphaned_ip_sets = []
    for ip in ip_sets:
        arn = f"arn:aws:wafv2:{args.region}:{account_id}:{region_scope}/ipset/{ip['Name']}/{ip['Id']}"
        if arn not in all_ip_set_arns:
            orphaned_ip_sets.append({"Name": ip["Name"], "Id": ip["Id"], "ARN": arn})

    result = {
        "scope": args.scope,
        "region": args.region,
        "orphaned_rule_groups": orphaned_rule_groups,
        "orphaned_ip_sets": orphaned_ip_sets,
    }

    if args.output == "json":
        print(json.dumps(result, indent=2))
        return 0

    # Text output
    if orphaned_rule_groups or orphaned_ip_sets:
        if orphaned_rule_groups:
            print("Orphaned rule groups (not referenced by any Web ACL):")
            for r in orphaned_rule_groups:
                print(f"  - {r['Name']} (Id: {r['Id']})")
        if orphaned_ip_sets:
            print("Orphaned IP sets (not referenced by any Web ACL rule):")
            for r in orphaned_ip_sets:
                print(f"  - {r['Name']} (Id: {r['Id']})")
        print("\nTo remove: use AWS Console or CLI (delete_rule_group / delete_ip_set) after verifying.")
        return 0
    else:
        print("No orphaned rule groups or IP sets found.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
