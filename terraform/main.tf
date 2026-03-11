terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 4.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# ------------------------------------------------------------------------------
# Web ACL
# ------------------------------------------------------------------------------
resource "aws_wafv2_web_acl" "cms" {
  name        = var.web_acl_name
  description = "WAF Web ACL for CMS - managed as code to prevent drift"
  scope       = var.scope

  default_action {
    allow {}
  }

  # AWS Managed Rules - Core Rule Set (with scope-down for CMS paths)
  dynamic "rule" {
    for_each = var.enable_managed_core_rule_set ? [1] : []
    content {
      name     = "AWS-AWSManagedRulesCommonRuleSet"
      priority = 10
      override_action {
        none {}
      }
      statement {
        managed_rule_group_statement {
          vendor_name = "AWS"
          name        = "AWSManagedRulesCommonRuleSet"
          dynamic "scope_down_statement" {
            for_each = length(var.cms_allowlist_path_prefixes) > 0 ? [1] : []
            content {
              not_statement {
                statement {
                  or_statement {
                    dynamic "statement" {
                      for_each = var.cms_allowlist_path_prefixes
                      content {
                        byte_match_statement {
                          search_string         = statement.value
                          field_to_match {
                            uri_path {}
                          }
                          text_transformation {
                            priority = 0
                            type     = "LOWERCASE"
                          }
                          positional_constraint = "STARTS_WITH"
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }

  # AWS Managed Rules - Known Bad Inputs
  dynamic "rule" {
    for_each = var.enable_known_bad_inputs ? [1] : []
    content {
      name     = "AWS-AWSManagedRulesKnownBadInputsRuleSet"
      priority = 20
      override_action {
        none {}
      }
      statement {
        managed_rule_group_statement {
          vendor_name = "AWS"
          name        = "AWSManagedRulesKnownBadInputsRuleSet"
        }
      }
    }
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = "${var.web_acl_name}-main"
    sampled_requests_enabled   = true
  }

  tags = var.tags
}
