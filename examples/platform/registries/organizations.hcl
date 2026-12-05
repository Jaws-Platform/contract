organization "company" {
  primary_contact = "head-office"
  contacts = {
    billing    = "finance"
    security   = "security-desk"
    operations = "platform-ops"
  }

  access "read_only" {
    groups = ["Cloud Auditors"]
  }

  ou "Workloads" {
    primary_contact = "field-office"
    contacts        = { operations = "platform-ops" }

    ou "Research" {
      accounts = ["development", "staging"]
      contacts = { operations = "research-ops" }

      access "administrator" {
        groups = ["Research Operators"]
      }
    }
  }
}
