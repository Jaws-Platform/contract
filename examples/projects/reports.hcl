contract_version = "0.14.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
