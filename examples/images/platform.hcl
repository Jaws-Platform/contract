contract_version = "0.19.0"
tooling_account  = "tools"
registries       = ["environments", "accounts", "applications"]

infrastructure "public-image" {
  kind       = "image-repository"
  visibility = "public"
  on_removal = "retain"
}

infrastructure "private-image" {
  kind       = "image-repository"
  visibility = "private"
  on_removal = "retain"
}

pipeline "image-release" {
  workload           = "publish-image"
  project_inputs     = ["repository"]
  github_environment = "publish"
}
