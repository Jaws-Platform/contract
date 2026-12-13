pipeline "rook-fit" {
  workload                   = "gpu-training"
  environment                = environment.dev
  allowed_profiles           = ["single-regular", "single-spot"]
  project_inputs             = ["entrypoint", "dataset", "output"]
  submission_inputs          = ["profile", "image_digest", "snapshot", "config"]
  optional_submission_inputs = ["wall_time", "gpu_time", "retries"]
  reads                      = ["games/audited"]
  writes                     = ["rook/candidates"]
  checkpoints                = "rook/recovery"
  resume                     = "last-complete-compatible-checkpoint"
  qualification_job          = "qualify"
}

pipeline "rook-restore" {
  workload          = "restore-qualification"
  environment       = environment.dev
  profile           = "single-regular" # Fixed by the owner for rook / job.qualify
  project_inputs    = ["restore_test", "fixture"]
  submission_inputs = ["image_digest"]
  max_wall_seconds  = 1200
  max_gpu_seconds   = 600
  writes            = ["rook/qualification"]
  restore_issuer    = "training-checks"
}
