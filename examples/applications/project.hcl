contract_version = "0.15.0"
project          = "datasets"

resource "inputs" {
  uses        = "private-bucket"
  environment = "prod"
}
