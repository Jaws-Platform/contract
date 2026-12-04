organization "company" {
  access "read_only" {
    groups = ["Cloud Auditors"]
  }

  ou "Workloads" {
    ou "Research" {
      accounts = ["development", "staging"]

      access "administrator" {
        groups = ["Research Operators"]
      }
    }
  }
}
