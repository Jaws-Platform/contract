contract_version = "0.8.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
