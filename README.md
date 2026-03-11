# CMS — WAF Guidance

A toolkit and guide for tuning **AWS WAF** when protecting **CMS** (WordPress, Drupal, etc.) workloads—with a focus on **avoiding configuration drift** and **orphaned resources**.

**Repo:** [github.com/supermaj09/CMS---WAF-Guidance](https://github.com/supermaj09/CMS---WAF-Guidance)

## Using this repo in Cursor

1. **Open in Cursor:** File → Open Folder → choose this repo (`aws-waf-cms-drift-guard` or `CMS---WAF-Guidance`).
2. **Git & GitHub:** Sign in with **Command Palette** (`Cmd+Shift+P`) → **GitHub: Sign in**. Then use **Source Control** (branch icon) to commit and **Git: Push** to `origin` (remote: `https://github.com/supermaj09/CMS---WAF-Guidance.git`).
3. **Project rules:** The `.cursor/rules/` folder contains a rule so Cursor’s AI keeps context for AWS WAF, Terraform, and CMS tuning when you work in this repo.

## What This Repo Covers

| Problem | Solution |
|--------|----------|
| **Configuration drift** | WAF changes made in the console or by other teams diverge from your source of truth. | IaC (Terraform) + drift detection scripts |
| **Orphaned resources** | Unused rule groups, rules, or IP sets left behind after refactors or decommissioning. | Audit scripts to find and optionally clean orphaned WAF resources |
| **CMS-specific tuning** | Generic WAF rules can block legitimate CMS traffic (admin, plugins, themes). | CMS-aware rule sets and tuning guidance |

## Quick Start

1. **Clone and explore**
   ```bash
   git clone https://github.com/supermaj09/CMS---WAF-Guidance.git
   cd CMS---WAF-Guidance
   ```

2. **Define WAF as code** (recommended to prevent drift)
   ```bash
   cd terraform/
   terraform init
   terraform plan   # Review before apply
   terraform apply
   ```

3. **Detect drift and orphans**
   ```bash
   pip install -r scripts/requirements.txt
   export AWS_PROFILE=your-profile
   python scripts/detect_drift.py
   python scripts/find_orphaned_resources.py
   ```

4. **Tune for your CMS**
   - See [docs/CMS_TUNING_GUIDE.md](docs/CMS_TUNING_GUIDE.md) for rule recommendations and allowlists.

## Repository Structure

```
CMS---WAF-Guidance/
├── README.md                 # This file
├── docs/
│   ├── CMS_TUNING_GUIDE.md   # CMS-specific WAF tuning (WordPress, Drupal, etc.)
│   └── DRIFT_AND_ORPHANS.md  # How drift and orphans happen, and how to avoid them
├── terraform/                # Example WAF v2 + Web ACL for CMS (single source of truth)
│   ├── main.tf
│   ├── variables.tf
│   └── outputs.tf
├── baselines/                # Optional: store exported Web ACL JSON for drift comparison
├── scripts/
│   ├── requirements.txt
│   ├── README.md
│   ├── detect_drift.py       # Compare live WAF config to a baseline JSON
│   └── find_orphaned_resources.py  # Find unused rule groups and IP sets
└── .github/
    └── workflows/            # Optional: scheduled drift checks
        └── waf-drift-check.yml
```

## Requirements

- **AWS CLI** configured (credentials or profile)
- **Python 3.9+** for scripts
- **Terraform 1.x** if using the Terraform examples

## Contributing

Contributions are welcome: CMS-specific rule suggestions, more IaC examples (e.g. CloudFormation), or improvements to the drift/orphan scripts. Please open an issue or PR.

## Pushing this repo to GitHub

If you have this content locally and want to push it to [CMS---WAF-Guidance](https://github.com/supermaj09/CMS---WAF-Guidance):

```bash
cd /path/to/this/folder
git init
git add .
git commit -m "Initial commit: AWS WAF CMS drift guard and tuning guidance"
git branch -M main
git remote add origin https://github.com/supermaj09/CMS---WAF-Guidance.git
git push -u origin main
```

Use a personal access token or SSH if you have push access to `supermaj09/CMS---WAF-Guidance`.

## License

MIT
