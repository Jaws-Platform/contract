contract_version = "0.15.0"
tooling_account  = "tooling"

project "reports" {
  repository = "https://github.com/example-org/reports"
  infrastructure_grants = {
    "s3-bucket" = {
      infrastructure  = ["private-bucket"]
      environments    = []
      max_per_project = 3 / 2
    }
  }
}
