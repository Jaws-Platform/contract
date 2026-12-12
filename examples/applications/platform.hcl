contract_version = "0.14.0"
tooling_account  = "tooling"
registries       = ["applications", "organizations", "projects", "infrastructure"]

# Fictional accounts for this example.
account "tooling" {
  aws_account_id = "111111111111"
}
account "development" {
  aws_account_id = "222222222222"
  environment    = "dev"
}
account "production" {
  aws_account_id = "333333333333"
  environment    = "prod"
}
