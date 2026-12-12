contract_version = "0.17.0"
project          = "catalog-api"

deployment "release" {
  inputs = { acceptance_test = "tests/acceptance.py" }
}
