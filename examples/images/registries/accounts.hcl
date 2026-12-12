account "tools" {
  aws_account_id = "111111111111"
  environment    = environment.automation
}

account "production" {
  aws_account_id = "444444444444"
  environment    = environment.prod
}
