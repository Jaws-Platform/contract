package contract_test

import (
	"io/fs"
	"strings"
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

func TestSchemaVersions(t *testing.T) {
	for _, version := range []string{"0.11.0", "0.12.0", "0.13.0", "0.14.0", "0.15.0", "0.16.0", "0.17.0", "0.18.0", "0.19.0", "0.20.0", "0.22.0"} {
		fsys, err := contract.SchemasFor(version)
		if err != nil {
			t.Fatal(err)
		}
		for _, kind := range []string{"platform", "project"} {
			raw, err := fs.ReadFile(fsys, kind+".schema.json")
			if err != nil || !strings.Contains(string(raw), `"const": "`+version+`"`) {
				t.Fatalf("%s %s: unexpected schema, %v", version, kind, err)
			}
		}
	}
	// No declaration version 0.21.0 exists: that release left the schemas unchanged.
	for _, version := range []string{"0.10.0", "0.21.0"} {
		if _, err := contract.SchemasFor(version); err == nil {
			t.Fatalf("unsupported version %s resolved", version)
		}
	}
}

func TestExamples(t *testing.T) {
	if err := fstest.TestFS(examples.Files(), "gpu/platform.hcl", "gpu/project.hcl", "gpu/experiments/run-42.json",
		"applications/platform.hcl", "applications/project.hcl",
		"managed-static-site/platform.hcl", "managed-static-site/project.hcl",
		"applications/registries/applications.hcl", "applications/registries/projects.hcl",
		"applications/registries/infrastructure.hcl", "applications/registries/organizations.hcl",
		"platform/platform.hcl", "platform/registries/projects.hcl",
		"platform/registries/contacts.hcl", "rejected/account-contacts.hcl",
		"platform/registries/organizations.hcl", "platform/registries/identities.hcl", "rejected/account-access.hcl",
		"platform/registries/infrastructure.hcl", "projects/docs.hcl", "projects/reports.hcl", "projects/cost-reports.hcl",
		"rejected/retarget.hcl", "rejected/bucket-absent-grant.hcl", "rejected/bucket-environment.hcl",
		"rejected/bucket-name.hcl", "rejected/bucket-versioning.hcl", "rejected/stage-account-alias.hcl",
		"rejected/service-pipeline.hcl", "rejected/service-retarget.hcl",
		"expressions/platform.hcl", "expressions/expected.json", "expressions/registries/projects.hcl",
		"expressions/rejected/errors.json", "expressions/rejected/local-cycle.hcl",
		"image-check/labels.json", "pipelines/cases.json", "images/platform.hcl", "images/registries/applications.hcl", "images/requests/gateway.hcl"); err != nil {
		t.Fatal(err)
	}
}
