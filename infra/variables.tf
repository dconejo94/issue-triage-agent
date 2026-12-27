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
  description = "Commit SHA of the container image in GHCR to run first. Later releases come from deploy.yml."
  type        = string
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

variable "min_replicas" {
  description = "Replicas kept running. 0 lets the app scale to zero when idle."
  type        = number
  default     = 0
}

variable "max_replicas" {
  description = "Upper limit for scaling out under load."
  type        = number
  default     = 3
}

variable "llm_provider" {
  description = "LLM_PROVIDER for the app: none, openai, azure or fake."
  type        = string
  default     = "none"

  validation {
    condition     = contains(["none", "openai", "azure", "fake"], var.llm_provider)
    error_message = "llm_provider must be none, openai, azure or fake."
  }
}

variable "ghcr_username" {
  description = "GitHub user that owns the GHCR package."
  type        = string
  default     = "dconejo94"
}

variable "ghcr_token" {
  description = "Read-only GitHub token to pull a private GHCR image. Leave null for a public package."
  type        = string
  default     = null
  sensitive   = true
}
