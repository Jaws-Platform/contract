contract_version = "0.22.0"
project          = "atlas-api"

deployment "release" {
  pipeline = "atlas-release"

  stage "omega" {
    check = "image"
  }

  stage "alpha" {}

  stage "beta" {}

  stage "gamma" {}

  stage "zeta" {
    approval = "platform-owner"
  }
}
