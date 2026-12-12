# A registry file may still be written entirely with literals.
infrastructure "private-bucket" {
  kind       = "s3-bucket"
  visibility = "private"
  on_removal = "retain"
}
