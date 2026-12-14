contract_version = "0.22.0"
project          = "gateway"

resource "gateway" {
  uses        = "public-image"
  environment = "prod"
}

resource "gateway-builds" {
  uses        = "private-image"
  environment = "prod"
  keep_images = 20
}

job "publish" {
  inputs = { repository = "gateway" }
}
