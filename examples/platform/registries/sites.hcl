site "product-docs" {
  url         = "https://docs.example.com/"
  owned_files = ["index.html", "assets/site.css"]
}

site "staff-handbook" {
  url         = "https://handbook.example.com/"
  audience    = ["staff"]
  owned_files = ["index.html"]
}
