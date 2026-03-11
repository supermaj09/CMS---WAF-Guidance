# AWS WAF Tuning Guide for CMS (WordPress, Drupal, etc.)

Content Management Systems use dynamic URLs, admin panels, REST APIs, and third-party plugins. Default or overly strict WAF rules can block legitimate traffic. This guide helps you **tune** AWS WAF for CMS while keeping protection.

---

## 1. Use managed rule groups as a base

- **AWS Managed Rules – Core Rule Set (CRS)** and **Known Bad Inputs** are good starting points.
- For CMS, **allowlist** common paths and methods before enabling block-heavy rules, to avoid locking yourself out of wp-admin, Drupal admin, or API endpoints.

---

## 2. Paths to allowlist (by CMS)

### WordPress

| Path / pattern | Purpose |
|----------------|--------|
| `/wp-admin/*` | Admin dashboard (consider restricting by IP in addition). |
| `/wp-login.php` | Login; often targeted—keep WAF but allow POST. |
| `/wp-cron.php` | Cron; may be called by external cron services. |
| `/xmlrpc.php` | XML-RPC; disable if unused, or allowlist if needed for Jetpack etc. |
| `/wp-json/*` | REST API; required for Gutenberg, mobile apps, headless. |
| `/wp-content/uploads/*` | Uploaded media; ensure size limits don’t block large uploads. |

### Drupal

| Path / pattern | Purpose |
|----------------|--------|
| `/user/login` | User login. |
| `/admin/*` | Admin UI. |
| `/node/*` | Content; ensure body inspection doesn’t break node save. |
| `/rest/*` or custom API paths | REST/JSON:API; allowlist if you use headless or integrations. |

### Generic CMS

- Admin paths (e.g. `/admin`, `/administrator`, `/wp-admin`).
- Login and password-reset endpoints.
- REST/GraphQL API paths.
- Webhook or callback URLs used by plugins or external systems.

---

## 3. Rule tuning strategies

- **Scope down rules**: Use **Scope-down statements** so managed rules only run on paths that need inspection (e.g. exclude `/wp-content/uploads/` and `/wp-admin/admin-ajax.php` for certain rules).
- **Allow by method**: For admin or API paths, allow expected methods (e.g. GET/POST for login) so OPTIONS or legitimate POSTs aren’t blocked.
- **Adjust sensitivity**: Many managed rules have **sensitivity** or **oversize handling**; relax where needed for CMS (e.g. request body size for file uploads).
- **Use labels**: Add **labels** (e.g. `cms-path=wp-admin`) so you can identify which rule triggered in logs and tune or exclude by path.

---

## 4. Avoiding false positives

- **Log first, then block**: Start with **Count** action for new or strict rules; switch to **Block** after confirming no legitimate traffic is affected.
- **Metrics**: Use WAF metrics and sampled requests in **AWS WAF Console** or **Logging** (e.g. to S3 or Firehose) to see which rules fire on valid requests.
- **Allowlists over disable**: Prefer **allowlist** rules (e.g. “if path is /wp-json then skip this rule group”) over turning off a whole rule group, so you keep protection elsewhere.

---

## 5. Keeping config in code (no drift)

Define allowlists and scope-down statements in **Terraform** (see `terraform/` in this repo) so:

- Changes are reviewed and versioned.
- Drift can be detected by comparing live config to Terraform state.
- You avoid orphaned or duplicate rules from ad-hoc console edits.

For how drift and orphaned resources occur and how to detect them, see [DRIFT_AND_ORPHANS.md](DRIFT_AND_ORPHANS.md).
