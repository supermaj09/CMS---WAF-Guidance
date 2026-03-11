# Configuration Drift and Orphaned Resources in AWS WAF

In a **Zero Trust** model, the WAF is a critical enforcement point between the internet and CMS (Centers for Medicare & Medicaid Services) workloads. Drift (config that no longer matches your source of truth) or **WAFs that are configured but not attached** undermine that posture and can create a false sense of security while leaving real exposure. This doc explains how drift and orphaned resources happen and how to avoid them.

## What is configuration drift?

**Configuration drift** happens when the **actual** state of your AWS WAF (rules, rule groups, Web ACLs, associations) no longer matches your **intended** state—usually defined in code (Terraform, CloudFormation) or a documented baseline.

### Common causes

- Someone changes rules or priorities in the **AWS Console** without updating IaC.
- Different environments (dev/staging/prod) are updated manually and get out of sync.
- Emergency changes during an incident are never codified.
- Multiple teams or tools manage the same WAF without a single source of truth.

### Why it matters for CMS (Centers for Medicare & Medicaid Services)

- CMS applications need allowlists for admin paths, REST APIs, and integration endpoints. Drift can reintroduce overly strict rules and break admin or APIs.
- Orphaned rules or rule groups can still be referenced in other Web ACLs or accounts, causing confusion and accidental blocking.

---

## What are orphaned resources?

**Orphaned** WAF resources are those that are **no longer used** by any Web ACL (or by the resources you care about):

- **Rule groups** that are not referenced by any Web ACL in the account/region.
- **Rules** inside a Web ACL that were left behind after removing the rule group reference.
- **IP sets** or **regex sets** that are not referenced by any rule or rule group.

### How they appear

- After refactoring: you switch to a new rule group but forget to delete the old one.
- After decommissioning an application: the Web ACL is deleted but managed rule groups or custom IP sets remain.
- After copying configs across accounts/regions: duplicate or trial resources are left behind.

### Why clean them up?

- **Cost**: Some WAF features (e.g. custom rules, certain rule groups) have cost implications; unused resources can still incur charges or complicate billing.
- **Clarity**: Orphaned resources make it unclear what is actually in use and can lead to accidental re-use of outdated rules.
- **Compliance**: Audits expect only actively used resources; orphans can cause findings.

---

## How to avoid drift and orphans

1. **Use a single source of truth**
   - Define all WAF Web ACLs, rules, and rule groups in **Terraform** (or CloudFormation). Use the `terraform/` in this repo as a starting point.
   - Never make one-off changes only in the console; always change code and apply.

2. **Detect drift regularly**
   - Run `scripts/detect_drift.py` (or your own comparison) against Terraform state or an exported baseline.
   - Optionally run this in CI/CD or a scheduled job (e.g. `.github/workflows/waf-drift-check.yml`) and alert on differences.

3. **Audit for orphans**
   - Run `scripts/find_orphaned_resources.py` periodically to list rule groups and IP sets that are not attached to any Web ACL (in scope).
   - Delete or archive orphaned resources after verification.

4. **Document exceptions**
   - If you must make a temporary console change, document it and create a ticket to backport it into IaC and re-apply.

For CMS application tuning (what to allow/block without breaking admin or APIs), see [CMS_TUNING_GUIDE.md](CMS_TUNING_GUIDE.md).
