contract_version = "0.14.0"
project          = "docs"

resource "content" {
  uses        = "site-bucket"
  environment = "prod"
}

resource "web" {
  uses        = "public-static-site"
  environment = "prod"
  origin      = resource.content.origin
}

deployment "publish" {
  inputs = { directory = "site" }
}
