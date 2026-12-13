profile "single-regular" {
  instance_type   = "g5.xlarge"
  market          = "on-demand"
  max_hours       = 2
  max_gpu_seconds = 5400
  # One continuation requires review.
  recovery        = "review"
}

profile "single-spot" {
  instance_type   = "g5.xlarge"
  market          = "spot"
  max_hours       = 2
  max_gpu_seconds = 5400
  max_retries     = 3
  recovery        = "automatic-on-capacity-loss"
}
