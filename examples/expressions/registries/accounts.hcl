# Fictional account IDs for this example.
locals {
  account_ids = {
    tooling     = "111111111111"
    development = "222222222222"
    production  = "333333333333"
  }
  strict_production = true

  # One entry per workload account. The dynamic block below turns each into an account block.
  workload_accounts = {
    development = { environment = "dev", access = {} }
    production  = { environment = "prod", access = { read_only = ["reviewer@example.org"] } }
  }
}

account "tooling" {
  aws_account_id = local.account_ids[local.tooling]
  contacts       = "unmanaged"
}

# The iterator is named after the block type. It has a key and a value for each element.
dynamic "account" {
  for_each = local.workload_accounts
  labels   = [account.key]

  content {
    aws_account_id = local.account_ids[account.key]
    environment    = account.value.environment
    description    = account.key == "production" ? "Production workloads%{if local.strict_production} behind release approval%{endif}" : null

    # A nested dynamic block names its own iterator to keep the outer one readable.
    dynamic "access" {
      for_each = account.value.access
      iterator = grant
      labels   = [grant.key]

      content {
        users = grant.value
      }
    }
  }
}
