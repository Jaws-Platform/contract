contract_version = "0.22.0"
project          = "gauges"

resource "readings" {
  uses        = "archive"
  environment = "eu.live"
}
