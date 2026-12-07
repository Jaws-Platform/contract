// Package examples provides the public HCL fixtures shipped with the contract.
package examples

import (
	"embed"
	"io/fs"
)

//go:embed managed-static-site/*.hcl
//go:embed applications/*.hcl applications/registries/*.hcl
//go:embed platform/*.hcl platform/registries/*.hcl projects/*.hcl rejected/*.hcl
var files embed.FS

// Files returns a read-only filesystem rooted at the examples directory.
func Files() fs.FS {
	return files
}
