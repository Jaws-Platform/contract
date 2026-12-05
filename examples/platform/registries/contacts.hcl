# Fictional contact records. Keep real values in the protected platform repository.
primary_contact "head-office" {
  full_name    = "Jordan Example"
  company_name = "Example Systems"
  website_url  = "https://example.org"
  phone        = "+1 202 555 0110"
  address = {
    line1           = "100 Example Way"
    line2           = "Suite 200"
    city            = "Denver"
    state_or_region = "CO"
    postal_code     = "80202"
    country_code    = "US"
  }
}

primary_contact "field-office" {
  full_name = "Taylor Example"
  phone     = "+1 202 555 0111"
  address = {
    line1           = "200 Example Way"
    city            = "Denver"
    state_or_region = "CO"
    postal_code     = "80202"
    country_code    = "US"
  }
}

alternate_contact "finance" {
  name  = "Finance Desk"
  title = "Billing Operations"
  email = "finance@example.org"
  phone = "+1 202 555 0101"
}

alternate_contact "security-desk" {
  name  = "Security Desk"
  title = "Security Operations"
  email = "security@example.org"
  phone = "+1 202 555 0102"
}

alternate_contact "platform-ops" {
  name  = "Platform Operations"
  title = "Platform On-call"
  email = "platform-ops@example.org"
  phone = "+1 202 555 0103"
}

alternate_contact "research-ops" {
  name  = "Research Operations"
  title = "Research On-call"
  email = "research-ops@example.org"
  phone = "+1 202 555 0104"
}
