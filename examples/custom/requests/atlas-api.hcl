contract_version = "0.18.0"
project          = "atlas-api"

deployment "release" {
  inputs = { acceptance_test = "tests/acceptance.py" }
}
