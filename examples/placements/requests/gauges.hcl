contract_version = "0.19.0"
project          = "gauges"

resource "readings" {
  uses        = "archive"
  environment = "eu.live"
}
