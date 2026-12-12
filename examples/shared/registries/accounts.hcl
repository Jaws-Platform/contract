account "tooling" {
  aws_account_id = "111111111111"
  environment    = environment.tooling
}

account "shared-development" {
  aws_account_id = "222222222222"
  environment    = environment.dev
}

account "catalog-production" {
  aws_account_id = "333333333333"
  environment    = environment.prod
}

account "search-production" {
  aws_account_id = "444444444444"
  environment    = environment.prod
}
