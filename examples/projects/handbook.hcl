contract_version = "0.3.0"
project          = "handbook"

deployment "publish" {
  uses   = "staff-site"
  inputs = { directory = "dist" }
}
