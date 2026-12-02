variable "name" {
  type        = string
  description = "Base name for all resources in this module."
}

variable "environment" {
  type        = string
  description = "Environment name (dev, staging, prod)."
}

variable "region" {
  type        = string
  default     = "us-east-1"
}

variable "tags" {
  type        = map(string)
  default     = {}
}

locals {
  common_tags = merge(
    {
      Environment = var.environment
      ManagedBy   = "terraform"
    },
    var.tags,
  )
}

# Replace with the provider + resources this module owns.
# resource "aws_instance" "app" {
#   ami           = "ami-0000000000000000"
#   instance_type = "t3.small"
#   tags          = local.common_tags
# }

output "name" {
  value       = var.name
  description = "Echo of the resource base name."
}
