terraform {
    required_providers {
        azurerm = {
            source = "hashicorp/azurerm"
            version = "~> 4.0" 
        }
        azuread = {
            source = "hashicorp/azuread"
            version = "~> 3.0"
        }
        github = {
            source = "integrations/github"
            version = "~> 6.13"
        }
    }
}

provider "azurerm" {
    features {}
}

provider "azuread" {}

provider "github" {
    owner = "roerstrand"
}

resource "azurerm_resource_group" "main" {
 name = "enterprise-it-platform-rg"
 location = "swedencentral"
}

resource "azurerm_container_registry" "main" {
    name = "enterpriseitplatformacr"
    resource_group_name = azurerm_resource_group.main.name
    location = azurerm_resource_group.main.location
    sku = "Basic"
}

resource "azuread_application" "github_actions" {
    display_name = "enterprise-it-platform-github-actions"
}

resource "azuread_service_principal" "github_actions" {
    client_id = azuread_application.github_actions.client_id
}

resource "azuread_application_federated_identity_credential" "github_actions_main" {
    application_id = azuread_application.github_actions.id
    display_name = "github-actions-main-branch"
    audiences = ["api://AzureADTokenExchange"]
    issuer = "https://token.actions.githubusercontent.com"
    subject = "repo:roerstrand/enterprise-it-platform:ref:refs/heads/main"
}

resource "azurerm_role_assignment" "github_actions_acr_push" {
    scope = azurerm_container_registry.main.id
    role_definition_name = "AcrPush"
    principal_id = azuread_service_principal.github_actions.object_id
}

data "azurerm_client_config" "current" {}

resource "github_actions_variable" "azure" {
    for_each = {
        AZURE_CLIENT_ID = azuread_application.github_actions.client_id
        AZURE_TENANT_ID = data.azurerm_client_config.current.tenant_id
        AZURE_SUBSCRIPTION_ID = data.azurerm_client_config.current.subscription_id
    }

    repository = "enterprise-it-platform"
    variable_name = each.key
    value = each.value
}

resource "github_actions_variable" "acr_enabled" {
    repository = "enterprise-it-platform"
    variable_name = "ACR_ENABLED"
    value = "true"

    depends_on = [
        azurerm_role_assignment.github_actions_acr_push,
        azuread_application_federated_identity_credential.github_actions_main,
        github_actions_variable.azure,
    ]
}

output "github_actions_client_id" {
    value = azuread_application.github_actions.client_id
}

output "azure_tenant_id" {
    value = data.azurerm_client_config.current.tenant_id
}

output "azure_subscription_id" {
    value = data.azurerm_client_config.current.subscription_id
}
