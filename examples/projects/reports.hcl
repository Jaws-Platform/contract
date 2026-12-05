contract_version = "0.10.0"
project          = "reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
