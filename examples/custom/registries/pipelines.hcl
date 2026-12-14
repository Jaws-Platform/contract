pipeline "atlas-release" {
  workload = "container-service"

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
