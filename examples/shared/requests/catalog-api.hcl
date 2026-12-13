contract_version = "0.18.0"
project          = "catalog-api"

deployment "release" {
  inputs = {
    dockerfile      = "Dockerfile"
    smoke_test      = "tests/smoke.sh"
    acceptance_test = "tests/acceptance.py"
  }
}
