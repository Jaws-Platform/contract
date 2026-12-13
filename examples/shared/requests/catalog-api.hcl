contract_version = "0.19.0"
project          = "catalog-api"

deployment "release" {
  inputs = { dockerfile = "Dockerfile" }
}
