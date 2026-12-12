contract_version = "0.15.0"
tooling_account  = "tooling"

dynamic "module" {
  for_each = ["a"]
  labels   = [module.value]

  content {}
}
