locals {
  site_inputs     = ["directory"]
  release_targets = ["dev", "prod"]
  soak_minutes    = 5 * 3
}

pipeline "public-site" {
  workload       = "site-publish"
  project_inputs = local.site_inputs
}

pipeline "staff-site" {
  workload       = "private-site"
  project_inputs = local.site_inputs
}

# A null value leaves the field out, so dev has no approval and prod has no soak.
pipeline "api-release" {
  workload       = "container-service"
  project_inputs = ["acceptance_test"]
  stages = [for target in local.release_targets : {
    target        = target
    before_deploy = target == "prod" ? [{ approval = "release-owner" }] : null
    after_deploy  = target == "dev" ? [{ test = "project.acceptance_test" }, { healthy_for = "${local.soak_minutes}m" }] : null
  }]
}
