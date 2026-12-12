contract_version = "0.15.0"
tooling_account  = "tooling"

account "tooling" {
  aws_account_id = "111111111111"
}

dynamic "account" {
  for_each = { tooling = "222222222222" }
  labels   = [account.key]

  content {
    aws_account_id = account.value
  }
}
