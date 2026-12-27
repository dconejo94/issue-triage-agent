resource "azurerm_container_app" "api" {
  name                         = "ca-${local.name}"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = azurerm_resource_group.main.name
  revision_mode                = "Single"
  tags                         = local.tags

  # GHCR packages are private by default. Pass a read-only token to pull them.
  dynamic "secret" {
    for_each = var.ghcr_token == null ? [] : [1]
    content {
      name  = "ghcr-token"
      value = var.ghcr_token
    }
  }

  dynamic "registry" {
    for_each = var.ghcr_token == null ? [] : [1]
    content {
      server               = "ghcr.io"
      username             = var.ghcr_username
      password_secret_name = "ghcr-token"
    }
  }

  ingress {
    external_enabled = true
    target_port      = 8000
    transport        = "auto"

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = var.min_replicas
    max_replicas = var.max_replicas

    container {
      name   = "api"
      image  = "ghcr.io/dconejo94/issue-triage-agent:${var.image_tag}"
      cpu    = 0.5
      memory = "1Gi"

      env {
        name  = "GIT_SHA"
        value = var.image_tag
      }

      env {
        name  = "LLM_PROVIDER"
        value = var.llm_provider
      }

      # Restart the container if the process stops answering.
      liveness_probe {
        transport               = "HTTP"
        port                    = 8000
        path                    = "/health"
        initial_delay           = 5
        interval_seconds        = 15
        failure_count_threshold = 3
      }

      # Keep traffic away until the model is loaded.
      readiness_probe {
        transport               = "HTTP"
        port                    = 8000
        path                    = "/ready"
        interval_seconds        = 10
        failure_count_threshold = 3
        success_count_threshold = 1
      }
    }
  }

  # deploy.yml and rollback.yml change the running image and GIT_SHA on every
  # release. Terraform owns the shape of the app, the pipeline owns the version.
  lifecycle {
    ignore_changes = [
      template[0].container[0].image,
      template[0].container[0].env,
    ]
  }
}
