contract_version = "0.17.0"
project          = "search-api"

deployment "release" {
  inputs = { acceptance_test = "tests/acceptance.py" }
}
