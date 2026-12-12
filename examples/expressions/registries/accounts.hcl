# Fictional account IDs for this example.
locals {
  account_ids = {
    tooling     = "111111111111"
    development = "222222222222"
    production  = "333333333333"
  }
  strict_production = true
}

account "tooling" {
  aws_account_id = local.account_ids[local.tooling]
  contacts       = "unmanaged"
}

account "development" {
  aws_account_id = local.account_ids.development
  environment    = "dev"
}

account "production" {
  aws_account_id = local.account_ids["production"]
  environment    = "prod"
  description    = "Production workloads%{if local.strict_production} behind release approval%{endif}"
}
