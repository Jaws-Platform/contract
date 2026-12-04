# All names are fictional. Scopes include only registered member accounts.
account_access "company-audit" {
  group          = "Cloud Auditors"
  permission_set = "read_only"
  scope          = { organization = true }
}

account_access "research-operators" {
  group          = "Research Operators"
  permission_set = "administrator"
  scope          = { ou = ["Workloads", "Research"] }
}

account_access "production-review" {
  user           = "reviewer@example.org"
  permission_set = "read_only"
  scope          = { account = "production" }
}
