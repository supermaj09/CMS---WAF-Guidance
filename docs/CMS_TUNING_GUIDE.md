# AWS WAF Tuning Guide for CMS (Centers for Medicare & Medicaid Services)

This guide is for **CMS** (**C**enters for **M**edicare & **M**edicaid **S**ervices) application workloads in **Zero Trust** environments, where the WAF is a key enforcement point for external traffic. Agency applications often use dynamic URLs, admin panels, REST APIs, and integrations. Default or overly strict WAF rules can block legitimate traffic. This guide helps you **tune** AWS WAF for CMS applications while keeping protection.

---

## 1. Use managed rule groups as a base

- **AWS Managed Rules – Core Rule Set (CRS)** and **Known Bad Inputs** are good starting points.
- For CMS applications, **allowlist** common paths and methods before enabling block-heavy rules, to avoid locking yourself out of admin interfaces or API endpoints.

---

## 2. Paths to allowlist (for CMS applications)

### General agency application patterns

- Admin paths (e.g. `/admin`, `/administrator`, back-office UIs).
- Login and password-reset endpoints.
- REST/GraphQL API paths used by front-end or partner integrations.
- Webhook or callback URLs used by external systems or health checks.

### Common platforms (if used by CMS applications)

Some CMS applications may run on WordPress, Drupal, or similar platforms. If so, consider these path patterns in addition to the general patterns above.

#### WordPress

| Path / pattern | Purpose |
|----------------|--------|
| `/wp-admin/*` | Admin dashboard (consider restricting by IP in addition). |
| `/wp-login.php` | Login; often targeted—keep WAF but allow POST. |
| `/wp-cron.php` | Cron; may be called by external cron services. |
| `/xmlrpc.php` | XML-RPC; disable if unused, or allowlist if needed for Jetpack etc. |
| `/wp-json/*` | REST API; required for Gutenberg, mobile apps, headless. |
| `/wp-content/uploads/*` | Uploaded media; ensure size limits don’t block large uploads. |

#### Drupal

| Path / pattern | Purpose |
|----------------|--------|
| `/user/login` | User login. |
| `/admin/*` | Admin UI. |
| `/node/*` | Content; ensure body inspection doesn’t break node save. |
| `/rest/*` or custom API paths | REST/JSON:API; allowlist if you use headless or integrations. |

---

## 3. Rule tuning strategies

- **Scope down rules**: Use **Scope-down statements** so managed rules only run on paths that need inspection (e.g. exclude static assets or known-good admin/API paths where appropriate).
- **Allow by method**: For admin or API paths, allow expected methods (e.g. GET/POST for login) so OPTIONS or legitimate POSTs aren’t blocked.
- **Adjust sensitivity**: Many managed rules have **sensitivity** or **oversize handling**; relax where needed for CMS applications (e.g. request body size for file uploads).
- **Use labels**: Add **labels** (e.g. `cms-app=admin`) so you can identify which rule triggered in logs and tune or exclude by path.

---

## 4. Avoiding false positives

- **Log first, then block**: Start with **Count** action for new or strict rules; switch to **Block** after confirming no legitimate traffic is affected.
- **Metrics**: Use WAF metrics and sampled requests in **AWS WAF Console** or **Logging** (e.g. to S3 or Firehose) to see which rules fire on valid requests.
- **Allowlists over disable**: Prefer **allowlist** rules (e.g. “if path is /api/ then skip this rule group”) over turning off a whole rule group, so you keep protection elsewhere.

---

## 5. Keeping config in code (no drift)

Define allowlists and scope-down statements in **Terraform** (see `terraform/` in this repo) so that:

- Changes are reviewed and versioned.
- Drift can be detected by comparing live config to Terraform state.
- You avoid orphaned or duplicate rules from ad-hoc console edits.

For how drift and orphaned resources occur and how to detect them, see [DRIFT_AND_ORPHANS.md](DRIFT_AND_ORPHANS.md).
