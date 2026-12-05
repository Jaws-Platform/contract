contract_version = "0.10.0"

# Different aliases still resolve to the same fictional AWS account.
account "api-development" {
  aws_account_id = "222222222222"
}

account "web-production" {
  aws_account_id = "222222222222"
}

onboarding "api" {
  repository   = "https://git.example.org/services/api"
  environments = { dev = "api-development" }
}

onboarding "web" {
  repository   = "https://git.example.org/services/web"
  environments = { prod = "web-production" }
}
