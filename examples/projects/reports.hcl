contract_version = "0.13.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
