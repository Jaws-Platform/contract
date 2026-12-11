contract_version = "0.13.0"
project          = "datasets"

resource "inputs" {
  uses        = "private-bucket"
  environment = "prod"
}
