variable "aws_region" {
  description = "AWS region for WAF resources (must be a supported WAF region, e.g. us-east-1)."
  type        = string
  default     = "us-east-1"
}

variable "web_acl_name" {
  description = "Name of the Web ACL (e.g. my-cms-waf)."
  type        = string
}

variable "scope" {
  description = "Scope of the Web ACL: CLOUDFRONT or REGIONAL."
  type        = string
  default     = "REGIONAL"
  validation {
    condition     = contains(["CLOUDFRONT", "REGIONAL"], var.scope)
    error_message = "Scope must be CLOUDFRONT or REGIONAL."
  }
}

variable "cms_allowlist_path_prefixes" {
  description = "Path prefixes to exclude from strict managed rules (e.g. /wp-admin, /wp-json). Used in scope-down for CMS."
  type        = list(string)
  default     = ["/wp-admin", "/wp-json", "/wp-login.php", "/xmlrpc.php"]
}

variable "enable_managed_core_rule_set" {
  description = "Enable AWS Managed Rules - Core Rule Set."
  type        = bool
  default     = true
}

variable "enable_known_bad_inputs" {
  description = "Enable AWS Managed Rules - Known Bad Inputs."
  type        = bool
  default     = true
}

variable "tags" {
  description = "Tags to apply to WAF resources."
  type        = map(string)
  default     = {}
}
