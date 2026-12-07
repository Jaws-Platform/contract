contract_version = "0.12.0"
project          = "reports"

# Stage maps to a registered account but is outside the bucket grant.
resource "results" {
  uses        = "private-bucket"
  environment = "stage"
}
