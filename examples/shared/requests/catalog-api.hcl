contract_version = "0.20.0"
project          = "catalog-api"

deployment "release" {
  inputs = { dockerfile = "Dockerfile" }
}
