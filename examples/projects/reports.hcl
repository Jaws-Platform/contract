contract_version = "0.15.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
