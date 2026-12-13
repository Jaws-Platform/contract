account "tools" {
  aws_account_id = "111111111111"
  environment    = environment.automation
}

account "lab" {
  aws_account_id = "222222222222"
  environment    = environment.dev
}
