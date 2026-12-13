contract_version = "0.18.0"
tooling_account  = "tools"
registries       = ["environments", "accounts", "applications"]

infrastructure "archive" {
  kind       = "s3-bucket"
  visibility = "private"
  on_removal = "retain"
}

site "manual" {
  url = "https://manual.example.org/"
}

pipeline "publish-manual" {
  workload       = "site-publish"
  project_inputs = ["directory"]
}
