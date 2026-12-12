contract_version = "0.14.0"
project          = "datasets"

resource "inputs" {
  uses        = "private-bucket"
  environment = "prod"
}
