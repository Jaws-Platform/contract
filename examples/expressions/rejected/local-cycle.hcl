contract_version = "0.15.0"
tooling_account  = local.a

locals {
  a = local.b
  b = local.a
}
