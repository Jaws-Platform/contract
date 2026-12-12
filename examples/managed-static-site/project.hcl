contract_version = "0.14.0"
project          = "docs"

resource "web" {
  uses        = "public-static-site"
  environment = "prod"
}

deployment "publish" {
  inputs = { directory = "site" }
}
