contract_version = "0.18.0"
project          = "gauges"

resource "readings" {
  uses        = "archive"
  environment = "eu.live"
}
