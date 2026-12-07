contract_version = "0.12.0"
project          = "forecast"

job "train" {
  inputs = {
    profile    = "gpu-small"
    entrypoint = "scripts/train.py"
    dataset    = "forecast/training-data"
    output     = "forecast/models"
  }
}

deployment "release" {
  inputs = { acceptance_test = "tests/smoke.sh" }
}

deployment "release-status" {}
