variable "subscription_id" {
  description = "Azure subscription to deploy into."
  type        = string
}

variable "location" {
  description = "Azure region for every resource."
  type        = string
  default     = "eastus2"
}

variable "project" {
  description = "Short name used in resource names and tags."
  type        = string
  default     = "issue-triage-agent"
}

variable "environment" {
  description = "Deployment environment, used in resource names."
  type        = string
  default     = "prod"

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "image_tag" {
  description = "Commit SHA of the container image in GHCR to run."
  type        = string
  default     = "latest"
}

variable "log_retention_days" {
  description = "How long Log Analytics keeps logs, in days."
  type        = number
  default     = 30

  validation {
    condition     = var.log_retention_days >= 30 && var.log_retention_days <= 730
    error_message = "log_retention_days must be between 30 and 730."
  }
}
