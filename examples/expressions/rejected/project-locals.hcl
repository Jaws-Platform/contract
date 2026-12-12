contract_version = "0.15.0"
project          = "docs"

locals {
  directory = "site"
}

deployment "publish" {
  inputs = { directory = local.directory }
}
