contract_version = "0.8.0"
project          = "reports"

# Workforce permissions belong to the protected platform, never the consumer project.
account_access "self-grant" {
  user           = "reviewer@example.org"
  permission_set = "administrator"
  scope          = { account = "production" }
}
