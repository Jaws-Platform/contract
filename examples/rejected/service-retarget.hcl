contract_version = "0.10.0"
project          = "forecast"

# The status deployment accepts no target override from the project.
deployment "release-status" {
  inputs = { service = "forecast-api" }
}
