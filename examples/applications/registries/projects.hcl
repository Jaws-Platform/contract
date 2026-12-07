project "datasets" {
  repository  = "https://git.example.org/science/datasets"
  application = "research"
  targets     = ["prod"]

  infrastructure_grants = {
    "s3-bucket" = {
      infrastructure       = ["private-bucket"]
      environments         = ["prod"]
      max_per_project      = 1
      allowed_names        = ["inputs"]
      approval_required_in = ["prod"]
    }
  }
}

project "models" {
  repository  = "https://git.example.org/science/models"
  application = "research"
  targets     = ["dev"]
}
