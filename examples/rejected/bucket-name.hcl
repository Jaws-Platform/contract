contract_version = "0.15.0"
project          = "reports"

# The grant lists "results". Logical names are case-sensitive.
resource "Results" {
  uses        = "private-bucket"
  environment = "dev"
}
