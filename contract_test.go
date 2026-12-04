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
	if err := fstest.TestFS(examples.Files(), "platform/platform.hcl", "platform/registries/onboarding.hcl",
		"projects/docs.hcl", "rejected/retarget.hcl"); err != nil {
		t.Fatal(err)
	}
}
