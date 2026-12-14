package pipeline

import (
	"encoding/json"
	"io/fs"
	"slices"
	"testing"

	"github.com/Jaws-Platform/contract/examples"
)

type fitCase struct {
	Name, Pipeline    string
	Template, Project json.RawMessage
	Problems          []struct{ Field, Message string }
	Digest            string
}

func fitCases(t *testing.T) []fitCase {
	t.Helper()
	raw, err := fs.ReadFile(examples.Files(), "pipelines/cases.json")
	if err != nil {
		t.Fatal(err)
	}
	var cases []fitCase
	if err := json.Unmarshal(raw, &cases); err != nil {
		t.Fatal(err)
	}
	if len(cases) < 24 {
		t.Fatalf("only %d shared cases", len(cases))
	}
	return cases
}

func TestFitCases(t *testing.T) {
	for _, c := range fitCases(t) {
		t.Run(c.Name, func(t *testing.T) {
			template, err := DecodeTemplate(c.Template)
			if err != nil {
				t.Fatal(err)
			}
			project, err := DecodeProject(c.Project)
			if err != nil {
				t.Fatal(err)
			}
			var want []Problem
			for _, p := range c.Problems {
				want = append(want, Problem(p))
			}
			if got := Fit(c.Pipeline, template, project); !slices.Equal(got, want) {
				t.Fatalf("got  %+v\nwant %+v", got, want)
			}
			resolved, problems := Resolve("catalog-api", "release", c.Pipeline, template, project)
			digest := ""
			if problems == nil {
				digest = Digest(resolved)
			}
			if digest != c.Digest {
				t.Fatalf("digest %q, want %q", digest, c.Digest)
			}
		})
	}
}

// A misplaced stage must not hide a wrong value inside it.
func TestFitChecksStepsOfMisplacedStages(t *testing.T) {
	template := Template{Stages: []TemplateStage{{Name: "a"}, {Name: "b", HealthyFor: &Rule{Value: "5m"}}}}
	project := Project{Pipeline: "p", Stages: []Stage{{Name: "b", HealthyFor: "6m"}, {Name: "a"}}}
	want := []Problem{
		{"stage", "stages are in the order b, a; the template's order is a, b"},
		{"stage.b.healthy_for", `"6m" must be "5m"`},
	}
	if got := Fit("p", template, project); !slices.Equal(got, want) {
		t.Fatalf("got %+v", got)
	}
}

// An unusable template is the owner's fault, so none of it is blamed on the
// project, and it never crashes a reader.
func TestFitReportsAnUnusableTemplate(t *testing.T) {
	template := Template{Build: &TemplateBuild{}, Stages: []TemplateStage{{Name: "a", HealthyFor: &Rule{Min: "9m", Max: "5m"}}}}
	project := Project{Pipeline: "other", Build: &Build{Dockerfile: "Dockerfile", Check: "image"}, Stages: []Stage{{Name: "a", HealthyFor: "1m"}}}
	if got := Fit("p", template, project); !slices.Equal(got, template.Problems()) || len(got) != 3 {
		t.Fatalf("got %+v", got)
	}
}

func TestFitComparesDurationsByLength(t *testing.T) {
	for name, rule := range map[string]Rule{"fixed": {Value: "5m"}, "listed": {OneOf: []string{"5m", "10m"}}} {
		template := Template{Stages: []TemplateStage{{Name: "a", HealthyFor: &rule}}}
		project := Project{Pipeline: "p", Stages: []Stage{{Name: "a", HealthyFor: "300s"}}}
		if got := Fit("p", template, project); got != nil {
			t.Errorf("%s: %+v", name, got)
		}
	}
}
