contract_version = "0.15.0"
tooling_account  = "tooling"

dynamic "account" {
  for_each = { tooling = "111111111111" }
  labels   = [account.key, "extra"]

  content {
    aws_account_id = account.value
  }
}
