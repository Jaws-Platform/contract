pipeline "service-release" {
  workload       = "container-service"
  project_inputs = ["dockerfile"]
  stages = [
    { target = "dev", after_deploy = [{ test = "image.check" }] },
    { target = "prod", before_deploy = [{ approval = "platform-owner" }] },
  ]
}

pipeline "development-only" {
  workload       = "container-service"
  project_inputs = []
  stages         = [{ target = "dev", after_deploy = [{ test = "image.check" }] }]
}
