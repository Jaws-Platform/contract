contract_version = "0.6.0"
project          = "forecast"

# Forecast has a dev account and pipeline grants. It has no s3-bucket grant.
resource "results" {
  uses        = "private-bucket"
  environment = "dev"
}
