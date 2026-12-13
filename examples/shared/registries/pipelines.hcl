pipeline "service-release" {
  workload       = "container-service"
  project_inputs = ["dockerfile", "smoke_test", "acceptance_test"]
  stages = [
    { target = "dev", after_deploy = [{ test = "project.acceptance_test" }] },
    { target = "prod", before_deploy = [{ approval = "platform-owner" }] },
  ]
}

pipeline "development-only" {
  workload       = "container-service"
  project_inputs = ["acceptance_test"]
  stages         = [{ target = "dev", after_deploy = [{ test = "project.acceptance_test" }] }]
}
