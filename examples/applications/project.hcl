contract_version = "0.12.0"
project          = "datasets"

resource "inputs" {
  uses        = "private-bucket"
  environment = "prod"
}
