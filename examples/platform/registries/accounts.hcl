# Fictional account IDs for this example.
account "tooling" {
  aws_account_id = "111111111111"
}

account "development" {
  aws_account_id = "222222222222"
}

account "staging" {
  aws_account_id = "444444444444"
}

account "production" {
  aws_account_id = "333333333333"

  access "read_only" {
    users = ["reviewer@example.org"]
  }
}
