pipeline "atlas-release" {
  workload       = "container-service"
  project_inputs = []
  stages = [
    { target = "omega", after_deploy = [{ test = "image.check" }] },
    { target = "alpha" },
    { target = "beta" },
    { target = "gamma" },
    { target = "zeta", before_deploy = [{ approval = "platform-owner" }] },
  ]
}
