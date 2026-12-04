pipeline "public-site" {
  workload       = "site-publish"
  project_inputs = ["directory"]
}

pipeline "staff-site" {
  workload       = "private-site"
  project_inputs = ["directory"]
}

pipeline "model-training" {
  workload         = "gpu-training"
  project_inputs   = ["profile", "entrypoint", "dataset", "output"]
  allowed_profiles = ["gpu-small"]
  reads            = ["forecast/training-data"]
  writes           = ["forecast/models"]
  resume           = "last-complete-compatible-checkpoint"
}

pipeline "api-release" {
  workload       = "container-service"
  project_inputs = ["acceptance_test"]
  stages = [
    { target = "dev", after_deploy = [{ test = "project.acceptance_test" }, { healthy_for = "15m" }] },
    { target = "prod", before_deploy = [{ approval = "release-owner" }] }
  ]
}

pipeline "status-release" {
  workload       = "container-service"
  project_inputs = []
  stages         = [{ target = "prod" }]
}
