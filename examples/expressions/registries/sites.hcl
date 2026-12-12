locals {
  audiences = [
    { name = "staff", internal = true },
    { name = "contractors", internal = false },
  ]
  site_files = [
    { path = "index.html" },
    { path = "assets/site.css" },
  ]
}

site "product-docs" {
  url         = "https://docs.${local.domain}/"
  owned_files = local.site_files[*].path
}

site "staff-handbook" {
  url         = "https://handbook.${local.domain}/"
  audience    = [for a in local.audiences : a.name if a.internal]
  owned_files = [local.site_files[0].path]
}
