application "observations" {
  region                 = "eu-west-1"
  supported_environments = [environment["eu.live"]]
  environments           = [account.archive]

  projects = {
    gauges = {
      repository   = "https://github.com/example/gauges"
      environments = [environment["eu.live"]]
      infrastructure_grants = {
        "s3-bucket" = {
          infrastructure       = ["archive"]
          environments         = [environment["eu.live"]]
          max_per_project      = 1
          allowed_names        = ["readings"]
          approval_required_in = [environment["eu.live"]]
        }
      }
    }
  }
}

application "publishing" {
  placement = "operator"
  projects = {
    docs = {
      repository   = "https://github.com/example/docs"
      environments = []
      site         = "manual"
      deployments  = { publish = { pipeline = "publish-manual" } }
    }
  }
}
