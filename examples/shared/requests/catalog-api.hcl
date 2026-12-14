contract_version = "0.22.0"
project          = "catalog-api"

deployment "release" {
  pipeline = "service-release"

  build {
    dockerfile = "Dockerfile"
    check      = "image" # the command named in the image's label
  }

  stage "dev" {
    check = "image" # the same command, in the deployed container
  }

  stage "prod" {
    approval    = "platform-owner" # before the deploy
    healthy_for = "5m"             # after the deploy
  }
}
