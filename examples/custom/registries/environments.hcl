environment "omega" {
  display_name = "Omega"
  description  = "Run the first deployment and its smoke tests."
}

environment "alpha" {
  display_name = "Alpha"
  description  = "Test new API behavior with internal clients."
}

environment "beta" {
  display_name = "Beta"
  description  = "Exercise integrations with downstream services."
}

environment "gamma" {
  display_name = "Gamma"
  description  = "Validate the release candidate under representative load."
}

environment "zeta" {
  display_name = "Zeta"
  description  = "Serve approved releases to customers."
}

environment "preview" {
  display_name = "Preview"
  description  = "Reserve a location for future preview builds."
}

environment "automation" {
  display_name = "Automation"
  description  = "Run shared CI/CD services and coordinate application deployments."
  kind         = "tooling"
}
