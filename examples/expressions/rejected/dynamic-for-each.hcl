contract_version = "0.15.0"
tooling_account  = "tooling"

dynamic "account" {
  for_each = "tooling"
  labels   = [account.key]

  content {
    aws_account_id = "111111111111"
  }
}
