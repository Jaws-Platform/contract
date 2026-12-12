locals {
  repositories = "https://github.com/${local.org}"
  publish      = { publish = { pipeline = "public-site" } }
  stages       = { dev = "development", prod = "production" }
}

project "docs" {
  repository  = "${local.repositories}/product-docs"
  deployments = local.publish
  site        = "product-docs"
}

project "handbook" {
  repository  = "${local.repositories}/staff-handbook"
  deployments = { publish = { pipeline = "staff-site" } }
  site        = "staff-handbook"
}

project "forecast" {
  repository    = "${local.repositories}/forecast-service"
  deployments   = { release = { pipeline = "api-release", service = "forecast-api" } }
  environments  = local.stages
  image_sources = ["forecast-images"]
}

project "reports" {
  repository   = "${local.repositories}/reports"
  environments = local.stages

  infrastructure_grants = {
    "s3-bucket" = {
      infrastructure       = ["private-bucket"]
      environments         = [for stage, account in local.stages : stage]
      max_per_project      = 2
      allowed_names        = ["results", "archive"]
      approval_required_in = [for stage, account in local.stages : stage if stage == "prod"]
    }
  }
}
