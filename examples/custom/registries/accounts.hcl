account "tooling" {
  aws_account_id = "111111111111"
  environment    = environment.automation
}

# Shared inventory can serve a matching environment in multiple applications.
account "shared-omega" {
  aws_account_id = "222222222222"
  environment    = environment.omega
}

account "atlas-alpha" {
  aws_account_id = "333333333333"
  environment    = environment.alpha
}

account "atlas-beta" {
  aws_account_id = "444444444444"
  environment    = environment.beta
}

account "atlas-gamma" {
  aws_account_id = "555555555555"
  environment    = environment.gamma
}

account "atlas-zeta" {
  aws_account_id = "666666666666"
  environment    = environment.zeta
}
