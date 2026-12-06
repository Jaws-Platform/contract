application "research" {
  display_name = "Research Lab"
  description  = "Datasets and modeling tools."
  homepage     = "https://research.example.org"
  icon         = "assets/research.svg"
  tags         = { team = "science" }

  region       = "us-west-2"
  environments = { dev = "development", prod = "production" }
}

application "analytics" {
  region       = "us-west-2"
  environments = { prod = "production" }
}
