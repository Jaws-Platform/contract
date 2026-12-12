contract_version = "0.14.0"
project          = "cost-reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
