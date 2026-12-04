// Package contract provides the platform and project schemas from this release.
package contract

import (
	"embed"
	"io/fs"
)

//go:embed schema/*.schema.json
var schemaFiles embed.FS

// Schemas returns a read-only filesystem containing platform.schema.json and project.schema.json.
func Schemas() fs.FS {
	schemas, err := fs.Sub(schemaFiles, "schema")
	if err != nil {
		panic(err) // The embedded directory name is fixed at build time.
	}
	return schemas
}
