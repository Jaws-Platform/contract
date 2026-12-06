contract_version = "0.11.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
