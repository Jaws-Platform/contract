application "board-lab" {
  region                 = "us-west-2"
  supported_environments = [environment.dev]
  environments           = [account.lab]
  projects = {
    rook = {
      repository    = "https://github.com/example/rook"
      environments  = [environment.dev]
      image_sources = ["rook-builds"]
      max_concurrent_gpu_jobs = 2
      gpu_approval_window     = "30m" # Illustrative for both jobs
      training_approvers = {
        groups = ["Rook Training Leads"]
        users  = ["sam"]
      }
      manual_recovery_approvers = {
        groups = ["Rook Operators"]
        users  = ["alex"]
      }
      jobs = {
        qualify = { pipeline = "rook-restore" }
        train   = { pipeline = "rook-fit" }
      }
    }
  }
}
