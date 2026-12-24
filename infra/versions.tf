terraform {
  required_version = ">= 1.6"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 3.0"
    }
  }

  # State stays local until a remote backend is set up. To use Azure Storage:
  # backend "azurerm" {
  #   resource_group_name  = "tfstate"
  #   storage_account_name = "<unique name>"
  #   container_name       = "tfstate"
  #   key                  = "issue-triage-agent.tfstate"
  # }
}
