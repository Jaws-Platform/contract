contract_version = "0.15.0"
project          = "docs"

dynamic "deployment" {
  for_each = ["publish"]
  labels   = [deployment.value]

  content {
    inputs = { directory = "site" }
  }
}
