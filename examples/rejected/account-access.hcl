contract_version = "0.10.0"
project          = "reports"

# Workforce permissions belong to the protected platform, never the consumer project.
account "production" {
  aws_account_id = "333333333333"

  access "administrator" {
    users = ["reviewer@example.org"]
  }
}
