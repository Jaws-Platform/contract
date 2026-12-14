package pipeline

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"slices"
)

// ResolvedSchema names the form of a resolved pipeline.
const ResolvedSchema = "jaws.pipeline/1"

// Resolved is the pipeline one release runs: the template's identity and the
// project's values. It never changes after admission.
type Resolved struct {
	Schema     string  `json:"schema"`
	Project    string  `json:"project"`
	Deployment string  `json:"deployment"`
	Pipeline   string  `json:"pipeline"`
	Template   string  `json:"template"` // digest of the template
	Build      *Build  `json:"build,omitempty"`
	Stages     []Stage `json:"stage"`
}

// Digest names a template or a resolved pipeline: "sha256:" and the SHA-256
// of its compact JSON, with fields in declaration order. The values that
// Problems and Fit accept are printable ASCII without <, > or &, so no
// encoder's escaping rules affect the bytes.
func Digest(v any) string {
	raw, err := json.Marshal(v)
	if err != nil {
		panic(err) // The package's own types always encode.
	}
	return fmt.Sprintf("sha256:%x", sha256.Sum256(raw))
}

// Resolve returns the pipeline a release runs. Otherwise it returns the
// template's problems or, for a usable template, the project's.
func Resolve(project, deployment, name string, t Template, p Project) (Resolved, []Problem) {
	if problems := t.Problems(); problems != nil {
		return Resolved{}, problems
	}
	if problems := Fit(name, t, p); problems != nil {
		return Resolved{}, problems
	}
	resolved := Resolved{
		Schema: ResolvedSchema, Project: project, Deployment: deployment, Pipeline: name,
		Template: Digest(t), Stages: slices.Clone(p.Stages),
	}
	if p.Build != nil {
		build := *p.Build
		resolved.Build = &build
	}
	return resolved, nil
}
