pipeline "service-release" {
  workload = "container-service"

  build {
    dockerfile = { any = true }
    check      = "image"
  }

  stage "dev" {
    check = "image"
  }

  stage "prod" {
    approval    = "platform-owner"
    healthy_for = { min = "5m", max = "30m" }
  }
}

# This project builds its own image, so the template has no build block.
pipeline "development-only" {
  workload = "container-service"

  stage "dev" {
    check = "image"
  }
}
