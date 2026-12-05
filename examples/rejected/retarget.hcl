contract_version = "0.10.0"
project          = "docs"

deployment "publish" {
  inputs = {
    directory = "site"
    site      = "staff-handbook"
  }
}
