contract_version = "0.17.0"
project          = "gauges"

resource "readings" {
  uses        = "archive"
  environment = "eu.live"
}
