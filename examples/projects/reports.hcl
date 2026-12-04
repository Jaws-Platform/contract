contract_version = "0.5.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
