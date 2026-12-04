onboarding "docs" {
  repository = "https://github.com/example-org/product-docs"
  pipelines  = ["public-site"]
  site       = "product-docs"
}

onboarding "handbook" {
  repository = "https://gitlab.com/example-org/staff-handbook"
  pipelines  = ["staff-site"]
  site       = "staff-handbook"
}

onboarding "forecast" {
  repository    = "https://git.example.com/engineering/ml/forecast-service"
  pipelines     = ["model-training", "api-release"]
  environments  = { dev = "development", prod = "production" }
  image_sources = ["forecast-images"]
}

onboarding "reports" {
  repository   = "https://git.example.org/teams/reports"
  pipelines    = []
  environments = { dev = "development", stage = "development", prod = "production" }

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
  pipelines    = []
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
