contract_version = "0.15.0"

# Different aliases still resolve to the same fictional AWS account.
account "api-development" {
  aws_account_id = "222222222222"
  environment    = "dev"
}

account "web-production" {
  aws_account_id = "222222222222"
  environment    = "prod"
}

project "api" {
  repository   = "https://git.example.org/services/api"
  environments = { dev = "api-development" }
}

project "web" {
  repository   = "https://git.example.org/services/web"
  environments = { prod = "web-production" }
}
