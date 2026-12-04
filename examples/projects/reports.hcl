contract_version = "0.6.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
