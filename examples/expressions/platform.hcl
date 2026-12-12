contract_version = "0.15.0"
tooling_account  = local.tooling
registries       = ["accounts", "pipelines", "sites", "infrastructure", "projects"]

# Locals share one namespace across platform.hcl and every registry file.
locals {
  tooling = "tooling"
  org     = "example-org"
  domain  = "example.com"
}
