account "tools" {
  aws_account_id = "111111111111"
  environment    = environment.automation
}

account "admin" {
  aws_account_id = "222222222222"
  environment    = environment.governance
}

account "archive" {
  aws_account_id = "333333333333"
  environment    = environment["eu.live"]
}
