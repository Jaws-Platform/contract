contract_version = "0.11.0"
project          = "cost-reports"

resource "results" {
  uses        = "private-bucket"
  environment = "prod"
}
