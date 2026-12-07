contract_version = "0.12.0"
project          = "reports"

# Only the platform may specify versioning, even when the value matches the offering.
resource "results" {
  uses        = "private-bucket"
  environment = "dev"
  versioning  = true
}
