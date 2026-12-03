contract_version = "0.3.0"
project          = "forecast"

job "train" {
  uses = "model-training"
  inputs = {
    profile    = "gpu-small"
    entrypoint = "scripts/train.py"
    dataset    = "forecast/training-data"
    output     = "forecast/models"
  }
}

deployment "release" {
  uses   = "api-release"
  inputs = { acceptance_test = "tests/smoke.sh" }
}
