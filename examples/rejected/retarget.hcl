contract_version = "0.5.0"
project          = "docs"

deployment "publish" {
  uses = "public-site"
  inputs = {
    directory = "site"
    site      = "staff-handbook"
  }
}
