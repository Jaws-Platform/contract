contract_version = "0.7.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
