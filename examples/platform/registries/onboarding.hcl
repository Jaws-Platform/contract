onboarding "docs" {
  repository  = "https://github.com/example-org/product-docs"
  deployments = { publish = { pipeline = "public-site" } }
  site        = "product-docs"
}

onboarding "handbook" {
  repository  = "https://gitlab.com/example-org/staff-handbook"
  deployments = { publish = { pipeline = "staff-site" } }
  site        = "staff-handbook"
}

onboarding "forecast" {
  repository    = "https://git.example.com/engineering/ml/forecast-service"
  jobs          = { train = { pipeline = "model-training" } }
  deployments = {
    release        = { pipeline = "api-release", service = "forecast-api" }
    release-status = { pipeline = "status-release", service = "forecast-status" }
  }
  environments  = { dev = "development", prod = "production" }
  image_sources = ["forecast-images"]
}

onboarding "reports" {
  repository   = "https://git.example.org/teams/reports"
  environments = { dev = "development", stage = "staging", prod = "production" }

  resource_grants = {
    "s3-bucket" = {
      resource_types       = ["private-bucket"]
      environments         = ["dev", "prod"]
      max_per_project      = 2
      allowed_names        = ["results", "archive"]
      approval_required_in = ["prod"]
    }
  }
}

onboarding "cost-reports" {
  repository   = "https://git.example.org/teams/cost-reports"
  name_prefix  = "finance"
  environments = { dev = "development", prod = "production" }

  resource_grants = {
    "s3-bucket" = {
      resource_types       = ["private-bucket"]
      environments         = ["dev", "prod"]
      max_per_project      = 2
      allowed_names        = ["results"]
      approval_required_in = ["prod"]
    }
  }
}
