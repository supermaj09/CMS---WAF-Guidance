output "web_acl_id" {
  description = "ID of the WAFv2 Web ACL."
  value       = aws_wafv2_web_acl.cms.id
}

output "web_acl_arn" {
  description = "ARN of the WAFv2 Web ACL (use for ALB/API Gateway/CloudFront association)."
  value       = aws_wafv2_web_acl.cms.arn
}

output "web_acl_name" {
  description = "Name of the Web ACL."
  value       = aws_wafv2_web_acl.cms.name
}
