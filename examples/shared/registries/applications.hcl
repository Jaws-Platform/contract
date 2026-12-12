application "catalog" {
  region                 = "us-east-1"
  supported_environments = [environment.dev, environment.prod]
  environments           = [account.shared-development, account.catalog-production]

  projects = {
    catalog-api = {
      repository    = "https://github.com/example/catalog-api"
      environments  = [environment.dev, environment.prod]
      image_sources = ["catalog-images"]
      deployments   = { release = { pipeline = "service-release", service = "catalog-api" } }
    }
  }
}

application "search" {
  region                 = "us-east-1"
  supported_environments = [environment.dev, environment.prod]
  environments           = [account.shared-development, account.search-production]

  projects = {
    search-api = {
      repository    = "https://github.com/example/search-api"
      environments  = [environment.dev]
      image_sources = ["search-images"]
      deployments   = { release = { pipeline = "development-only", service = "search-api" } }
    }
  }
}
