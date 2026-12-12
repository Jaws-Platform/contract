// Package examples provides the public HCL fixtures shipped with the contract.
//
// The expressions directory pairs a platform written with local values and
// expressions with expected.json, the normalized declaration a reader must
// produce from it. Its rejected directory maps each file to its denial.
package examples

import (
	"embed"
	"io/fs"
)

//go:embed shared custom placements images
//go:embed managed-static-site/*.hcl
//go:embed applications/*.hcl applications/registries/*.hcl
//go:embed expressions/*.hcl expressions/*.json expressions/registries/*.hcl
//go:embed expressions/rejected/*.hcl expressions/rejected/*.json
//go:embed platform/*.hcl platform/registries/*.hcl projects/*.hcl rejected/*.hcl
var files embed.FS

// Files returns a read-only filesystem rooted at the examples directory.
func Files() fs.FS {
	return files
}
