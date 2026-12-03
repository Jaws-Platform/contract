onboarding "docs" {
  organization = "example-org"
  repository   = "product-docs"
  pipelines    = ["public-site"]
  site         = "product-docs"
}

onboarding "handbook" {
  organization = "example-org"
  repository   = "staff-handbook"
  pipelines    = ["staff-site"]
  site         = "staff-handbook"
}

onboarding "forecast" {
  organization  = "example-org"
  repository    = "forecast-service"
  pipelines     = ["model-training", "api-release"]
  environments  = { dev = "development", prod = "production" }
  image_sources = ["forecast-images"]
}
