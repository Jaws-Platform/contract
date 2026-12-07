contract_version = "0.12.0"
project          = "forecast"

# Forecast has a dev account and named operations. It has no s3-bucket grant.
resource "results" {
  uses        = "private-bucket"
  environment = "dev"
}
