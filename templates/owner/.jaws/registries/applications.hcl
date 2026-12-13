application "gateway" {
  region                 = "us-east-1"
  supported_environments = [environment.prod]
  environments           = [account.production]

  projects = {
    gateway = {
      repository   = "https://github.com/example/gateway"
      environments = [environment.prod]
      jobs         = { publish = { pipeline = "image-release" } }
      infrastructure_grants = {
        "image-repository" = {
          infrastructure  = ["public-image", "private-image"]
          environments    = [environment.prod]
          max_per_project = 2
          allowed_names   = ["gateway", "gateway-builds"]
        }
      }
    }
  }
}
