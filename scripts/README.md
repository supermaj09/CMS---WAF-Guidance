# Scripts

## Setup

```bash
pip install -r requirements.txt
export AWS_PROFILE=your-profile   # or configure AWS CLI normally
```

## detect_drift.py

Compares the live WAF Web ACL to a baseline JSON to detect configuration drift.

1. **Export a baseline** (after you've applied Terraform or set desired state):
   ```bash
   python detect_drift.py --export-baseline --web-acl-name my-cms-waf --scope REGIONAL --region us-east-1 > baselines/my-cms-waf.json
   ```
2. **Check for drift** (e.g. in CI or locally):
   ```bash
   python detect_drift.py --baseline baselines/my-cms-waf.json --web-acl-name my-cms-waf --scope REGIONAL --region us-east-1
   ```
   Exit code `2` means drift was detected.

3. **List Web ACLs** to find names:
   ```bash
   python detect_drift.py --list --scope REGIONAL --region us-east-1
   ```

## find_orphaned_resources.py

Lists rule groups and IP sets that are not referenced by any Web ACL in the given scope.

```bash
python find_orphaned_resources.py --scope REGIONAL --region us-east-1
python find_orphaned_resources.py --scope REGIONAL --region us-east-1 --output json
```

No destructive actions; use AWS Console or CLI to delete after verifying.
