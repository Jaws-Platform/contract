package contract_test

import (
	"testing"
	"testing/fstest"

	"github.com/Jaws-Platform/contract"
	"github.com/Jaws-Platform/contract/examples"
)

func TestSchemas(t *testing.T) {
	if err := fstest.TestFS(contract.Schemas(), "platform.schema.json", "project.schema.json"); err != nil {
		t.Fatal(err)
	}
}

func TestExamples(t *testing.T) {
	if err := fstest.TestFS(examples.Files(), "applications/platform.hcl", "applications/project.hcl",
		"applications/registries/applications.hcl", "applications/registries/projects.hcl",
		"applications/registries/infrastructure.hcl", "applications/registries/organizations.hcl",
		"platform/platform.hcl", "platform/registries/projects.hcl",
		"platform/registries/contacts.hcl", "rejected/account-contacts.hcl",
		"platform/registries/organizations.hcl", "platform/registries/identities.hcl", "rejected/account-access.hcl",
		"platform/registries/infrastructure.hcl", "projects/docs.hcl", "projects/reports.hcl", "projects/cost-reports.hcl",
		"rejected/retarget.hcl", "rejected/bucket-absent-grant.hcl", "rejected/bucket-environment.hcl",
		"rejected/bucket-name.hcl", "rejected/bucket-versioning.hcl", "rejected/stage-account-alias.hcl",
		"rejected/service-pipeline.hcl", "rejected/service-retarget.hcl"); err != nil {
		t.Fatal(err)
	}
}
