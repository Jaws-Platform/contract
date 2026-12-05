contract_version = "0.9.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
