infrastructure "private-bucket" {
  kind       = "s3-bucket"
  visibility = "private"
  on_removal = "retain"
}
