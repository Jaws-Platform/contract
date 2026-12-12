contract_version = "0.16.0"
project          = "gauges"

resource "readings" {
  uses        = "archive"
  environment = "eu.live"
}
