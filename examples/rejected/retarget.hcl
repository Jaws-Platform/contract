contract_version = "0.9.0"
project          = "docs"

deployment "publish" {
  inputs = {
    directory = "site"
    site      = "staff-handbook"
  }
}
