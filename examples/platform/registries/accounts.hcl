# Fictional account IDs for this example.
account "tooling" {
  aws_account_id = "111111111111"
  contacts       = "unmanaged"
}

account "development" {
  aws_account_id = "222222222222"
  environment    = "dev"
}

account "staging" {
  aws_account_id = "444444444444"
  environment    = "stage"
  contacts       = "inherit"
}

account "production" {
  aws_account_id     = "333333333333"
  environment        = "prod"
  primary_contact    = "field-office"
  unmanaged_contacts = ["operations"]

  contacts = {
    billing = {
      name  = "Production Finance"
      title = "Billing Operations"
      email = "production-finance@example.org"
      phone = "+1 202 555 0105"
    }
  }

  access "read_only" {
    users = ["reviewer@example.org"]
  }
}

account "management" {
  aws_account_id = "555555555555"
  contacts       = "inherit"
}
