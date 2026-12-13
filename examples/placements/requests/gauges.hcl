contract_version = "0.20.0"
project          = "gauges"

resource "readings" {
  uses        = "archive"
  environment = "eu.live"
}
