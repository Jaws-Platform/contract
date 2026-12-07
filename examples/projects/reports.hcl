contract_version = "0.12.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
