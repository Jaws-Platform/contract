application "atlas" {
  region                 = "us-west-2"
  supported_environments = [
    environment.alpha,
    environment.beta,
    environment.gamma,
    environment.omega,
    environment.preview,
    environment.zeta,
  ]

  environments = [
    account.shared-omega,
    account.atlas-alpha,
    account.atlas-beta,
    account.atlas-gamma,
    account.atlas-zeta,
  ]

  projects = {
    atlas-api = {
      repository    = "https://github.com/example/atlas-api"
      environments  = [
        environment.omega,
        environment.alpha,
        environment.beta,
        environment.gamma,
        environment.zeta,
      ]
      image_sources = ["atlas-ecr"]
      deployments   = { release = { pipeline = "atlas-release", service = "api" } }
    }
  }
}
