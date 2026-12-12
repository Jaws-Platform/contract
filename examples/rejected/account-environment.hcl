contract_version = "0.15.0"

# Fictional accounts. Each binding must use the environment its account declares.
account "development" {
  aws_account_id = "222222222222"
  environment    = "dev"
}

# An account with no environment cannot be bound to one.
account "shared" {
  aws_account_id = "666666666666"
}

application "research" {
  region       = "us-west-2"
  environments = { prod = "development", dev = "shared" }
}

project "datasets" {
  repository  = "https://git.example.org/science/datasets"
  application = "research"
  targets     = ["prod"]
}
