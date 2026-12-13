# Researcher's .jaws/project.hcl
contract_version = "0.20.0"
project          = "rook"

job "qualify" {
  inputs = {
    restore_test = "tests/restore"
    fixture      = "fixtures/restore-small.json"
  }
}

job "train" {
  inputs = {
    entrypoint = "bin/train"
    # Restore qualification is bound by the owner.
    dataset    = "games/audited"
    output     = "rook/candidates"
  }
}
