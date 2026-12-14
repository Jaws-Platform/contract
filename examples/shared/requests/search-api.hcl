contract_version = "0.22.0"
project          = "search-api"

deployment "release" {
  pipeline = "development-only"

  stage "dev" {
    check = "image"
  }
}
