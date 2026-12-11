contract_version = "0.13.0"
project          = "forecast"

# The project cannot select the status pipeline to shorten the API route.
deployment "release" {
  uses   = "status-release"
  inputs = { acceptance_test = "tests/smoke.sh" }
}
