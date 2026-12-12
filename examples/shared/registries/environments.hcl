environment "dev" {
  display_name = "Development"
  description  = "Build and test changes before promoting a release."
}

environment "prod" {
  display_name = "Production"
  description  = "Serve live traffic and store production data."
}

environment "tooling" {
  display_name = "Tooling"
  description  = "Run shared CI/CD services and coordinate application deployments."
  kind         = "tooling"
}
