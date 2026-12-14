// Package contract provides the platform and project schemas from this release.
package contract

import (
	"embed"
	"io/fs"
)

//go:embed schema/*.schema.json schema/v0.11.0/*.schema.json schema/v0.12.0/*.schema.json schema/v0.13.0/*.schema.json schema/v0.14.0/*.schema.json schema/v0.15.0/*.schema.json schema/v0.16.0/*.schema.json schema/v0.17.0/*.schema.json schema/v0.18.0/*.schema.json schema/v0.19.0/*.schema.json schema/v0.20.0/*.schema.json
var schemaFiles embed.FS

// Schemas returns a read-only filesystem containing platform.schema.json and project.schema.json.
func Schemas() fs.FS {
	schemas, err := fs.Sub(schemaFiles, "schema")
	if err != nil {
		panic(err) // The embedded directory name is fixed at build time.
	}
	return schemas
}

// SchemasFor returns the schemas for a supported declaration version.
func SchemasFor(version string) (fs.FS, error) {
	switch version {
	case "0.15.0":
		return fs.Sub(schemaFiles, "schema/v0.15.0")
	case "0.19.0":
		return fs.Sub(schemaFiles, "schema/v0.19.0")
	case "0.20.0":
		return fs.Sub(schemaFiles, "schema/v0.20.0")
	case "0.22.0":
		return Schemas(), nil
	case "0.18.0":
		return fs.Sub(schemaFiles, "schema/v0.18.0")
	case "0.17.0":
		return fs.Sub(schemaFiles, "schema/v0.17.0")
	case "0.16.0":
		return fs.Sub(schemaFiles, "schema/v0.16.0")
	case "0.14.0":
		return fs.Sub(schemaFiles, "schema/v0.14.0")
	case "0.13.0":
		return fs.Sub(schemaFiles, "schema/v0.13.0")
	case "0.12.0":
		return fs.Sub(schemaFiles, "schema/v0.12.0")
	case "0.11.0":
		return fs.Sub(schemaFiles, "schema/v0.11.0")
	default:
		return nil, &fs.PathError{Op: "open contract schemas", Path: version, Err: fs.ErrNotExist}
	}
}
