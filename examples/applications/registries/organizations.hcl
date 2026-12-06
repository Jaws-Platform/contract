organization "company" {
  display_name = "Example Company"
  description  = "Shared engineering and research teams."
  accounts     = ["tooling"]

  ou "Workloads" {
    ou "Science" {
      applications = ["research", "analytics"]

      access "read_only" {
        groups = ["Science Auditors"]
      }
    }
  }
}
