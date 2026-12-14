package pipeline

import (
	"encoding/json"
	"reflect"
	"slices"
	"testing"
)

func TestResolveGolden(t *testing.T) {
	tpl, _ := DecodeTemplate([]byte(serviceTemplate))
	prj, _ := DecodeProject([]byte(`{"pipeline":"service-release","build":{"dockerfile":"Dockerfile","check":"image"},"stage":[{"name":"dev","check":"image"},{"name":"prod","approval":"platform-owner","healthy_for":"5m"}]}`))
	got, problems := Resolve("catalog-api", "release", "service-release", tpl, prj)
	if problems != nil {
		t.Fatal(problems)
	}
	raw, _ := json.Marshal(got)
	const want = `{"schema":"jaws.pipeline/1","project":"catalog-api","deployment":"release","pipeline":"service-release","template":"sha256:8db4a77f4335eebb72fcc384edf8948273a282e3fa7ec2617d01e97f7768c72a","build":{"dockerfile":"Dockerfile","check":"image"},"stage":[{"name":"dev","check":"image"},{"name":"prod","approval":"platform-owner","healthy_for":"5m"}]}`
	if string(raw) != want {
		t.Fatalf("got %s", raw)
	}
	if d := Digest(got); d != "sha256:7dd3a74852e80b16831389880f18f96c75bf6fbdbbaf7f2dff0f1d7417b4a7e8" {
		t.Fatal(d)
	}
}

func TestDigestFollowsTheValues(t *testing.T) {
	resolve := func(max, healthyFor string) string {
		template := Template{Stages: []TemplateStage{{Name: "prod", HealthyFor: &Rule{Min: "5m", Max: max}}}}
		project := Project{Pipeline: "p", Stages: []Stage{{Name: "prod", HealthyFor: healthyFor}}}
		got, problems := Resolve("a", "release", "p", template, project)
		if problems != nil {
			t.Fatal(problems)
		}
		return Digest(got)
	}
	digests := map[string]bool{
		resolve("30m", "5m"): true, resolve("30m", "6m"): true, resolve("30m", "300s"): true, resolve("60m", "5m"): true,
	}
	if len(digests) != 4 {
		t.Fatalf("got %d different digests, want 4", len(digests))
	}
}

func TestResolveRefusesAnUnusableTemplate(t *testing.T) {
	template := Template{Stages: []TemplateStage{{Name: "prod", HealthyFor: &Rule{Min: "30m", Max: "5m"}}}}
	project := Project{Pipeline: "p", Stages: []Stage{{Name: "prod", HealthyFor: "7m"}}}
	got, problems := Resolve("a", "release", "p", template, project)
	want := []Problem{{"stage.prod.healthy_for", `min "30m" is above max "5m"`}}
	if !slices.Equal(problems, want) || !reflect.DeepEqual(got, Resolved{}) {
		t.Fatalf("got %+v, %+v", got, problems)
	}
}

// Invalid bytes would become U+FFFD in JSON, and two names would share a digest.
func TestResolveRefusesUnusableNames(t *testing.T) {
	template := Template{Stages: []TemplateStage{{Name: "prod"}}}
	for _, bad := range []string{"", "a\xff", "a b", "<&>", "a\n"} {
		for field, names := range map[string][3]string{"project": {bad, "release", "p"}, "deployment": {"a", bad, "p"}, "pipeline": {"a", "release", bad}} {
			got, problems := Resolve(names[0], names[1], names[2], template, Project{Pipeline: names[2], Stages: []Stage{{Name: "prod"}}})
			if len(problems) != 1 || problems[0].Field != "" || !reflect.DeepEqual(got, Resolved{}) {
				t.Errorf("%s %q: got %+v, %+v", field, bad, got, problems)
			}
		}
	}
}

func TestResolvedDoesNotShareTheProject(t *testing.T) {
	template := Template{Stages: []TemplateStage{{Name: "prod"}}}
	project := Project{Pipeline: "p", Stages: []Stage{{Name: "prod"}}}
	got, _ := Resolve("a", "release", "p", template, project)
	before := Digest(got)
	project.Stages[0].Name = "changed"
	if Digest(got) != before {
		t.Fatal("changing the project changed an admitted pipeline")
	}
}
