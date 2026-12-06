contract_version = "0.11.0"
project          = "datasets"

resource "inputs" {
  uses        = "private-bucket"
  environment = "prod"
}
