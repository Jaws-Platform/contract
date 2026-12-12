pipeline "atlas-release" {
  workload       = "container-service"
  project_inputs = ["acceptance_test"]
  stages = [
    { target = "omega", after_deploy = [{ test = "project.acceptance_test" }] },
    { target = "alpha" },
    { target = "beta" },
    { target = "gamma" },
    { target = "zeta", before_deploy = [{ approval = "platform-owner" }] },
  ]
}
