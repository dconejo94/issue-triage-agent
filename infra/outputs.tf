output "resource_group_name" {
  description = "Resource group that holds everything for this service."
  value       = azurerm_resource_group.main.name
}

output "container_app_environment_id" {
  description = "Container Apps environment the app runs in."
  value       = azurerm_container_app_environment.main.id
}

output "log_analytics_workspace_id" {
  description = "Workspace for app logs, metrics and alerts."
  value       = azurerm_log_analytics_workspace.main.id
}

output "app_url" {
  description = "Public URL of the API."
  value       = "https://${azurerm_container_app.api.ingress[0].fqdn}"
}
