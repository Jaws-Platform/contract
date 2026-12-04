# GitHub.com uses an owner and repository name. This project can publish
# built documentation to the public product-docs site.
onboarding "docs" {
  repository = "https://github.com/example-org/product-docs"
  pipelines  = ["public-site"]
  site       = "product-docs"
}

# GitLab.com hosts this repository under the example-org group. The staff-site
# pipeline targets a handbook whose site declaration limits its audience to staff.
onboarding "handbook" {
  repository = "https://gitlab.com/example-org/staff-handbook"
  pipelines  = ["staff-site"]
  site       = "staff-handbook"
}

# The company runs GitLab Self-Managed at git.example.com. The repository
# lives in the engineering group and ml subgroup. GPU training is independent
# of API releases, which use the mapped accounts and approved image source.
onboarding "forecast" {
  repository    = "https://git.example.com/engineering/ml/forecast-service"
  pipelines     = ["model-training", "api-release"]
  environments  = { dev = "development", prod = "production" }
  image_sources = ["forecast-images"]
}
