contract_version = "0.15.0"
tooling_account  = "tooling"

account "tooling" {
  aws_account_id = "111111111111"
}

account "production" {
  aws_account_id = "333333333333"
  environment    = "prod"
}

infrastructure "site-bucket" {
  kind       = "s3-bucket"
  visibility = "private"
  on_removal = "retain"
}

infrastructure "public-static-site" {
  kind       = "static-site"
  origin     = { uses = "site-bucket" }
  on_removal = "retain"
}

site "product-docs" {
  url = "https://docs.example.com/"
  hosting = {
    resource       = "web"
    environment    = "prod"
    hosted_zone_id = "Z0123456789EXAMPLE"
    error_page     = "404.html"
  }
}

pipeline "public-site" {
  workload       = "site-publish"
  project_inputs = ["directory"]
}

project "docs" {
  repository   = "https://github.com/example-org/product-docs"
  name_prefix  = "example-docs"
  deployments  = { publish = { pipeline = "public-site" } }
  site         = "product-docs"
  environments = { prod = "production" }

  infrastructure_grants = {
    "s3-bucket" = {
      infrastructure       = ["site-bucket"]
      dependencies         = { "public-static-site" = ["site-bucket"] }
      environments         = ["prod"]
      max_per_project      = 2
      allowed_names        = ["web", "content"]
      approval_required_in = ["prod"]
    }
    "static-site" = {
      infrastructure  = ["public-static-site"]
      environments    = ["prod"]
      max_per_project = 1
      allowed_names   = ["web"]
    }
  }
}
