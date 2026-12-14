package pipeline

import (
	"encoding/json"
	"testing"
)

const serviceTemplate = `{"build":{"dockerfile":{"any":true},"check":"image"},"stage":[{"name":"dev","check":"image"},{"name":"prod","approval":"platform-owner","healthy_for":{"min":"5m","max":"30m"}}]}`

func TestTemplateRoundTrip(t *testing.T) {
	got, err := DecodeTemplate([]byte(serviceTemplate))
	if err != nil {
		t.Fatal(err)
	}
	if p := got.Problems(); p != nil {
		t.Fatal(p)
	}
	raw, _ := json.Marshal(got)
	if string(raw) != serviceTemplate {
		t.Fatalf("got %s", raw)
	}
}

func TestDecodeIsStrict(t *testing.T) {
	for name, raw := range map[string]string{
		"unknown step":    `{"stage":[{"name":"dev","bake":"5m"}]}`,
		"unknown form":    `{"stage":[{"name":"dev","healthy_for":{"at_least":"5m"}}]}`,
		"two forms":       `{"stage":[{"name":"dev","healthy_for":{"min":"5m","max":"9m","any":true}}]}`,
		"half a range":    `{"stage":[{"name":"dev","healthy_for":{"min":"5m"}}]}`,
		"any is false":    `{"build":{"dockerfile":{"any":false}},"stage":[{"name":"dev"}]}`,
		"empty literal":   `{"stage":[{"name":"dev","approval":""}]}`,
		"null step":       `{"stage":[{"name":"dev","approval":null}]}`,
		"key in capitals": `{"stage":[{"name":"dev","Check":"image"}]}`,
		"trailing data":   serviceTemplate + `{}`,
	} {
		if _, err := DecodeTemplate([]byte(raw)); err == nil {
			t.Errorf("%s: accepted", name)
		}
	}
	if _, err := DecodeProject([]byte(`{"pipeline":"p","stage":[{"name":"dev","check":""}]}`)); err == nil {
		t.Error("a project step written as an empty string was accepted")
	}
}

// Readers that keep the first, the last or a mixture of repeated keys would
// see different pipelines in one document.
func TestDecodeRefusesAmbiguousKeys(t *testing.T) {
	const stages = `"stage":[{"name":"dev","check":"image"},{"name":"prod","approval":"platform-owner"}]`
	for name, raw := range map[string]string{
		"stage twice":       `{"pipeline":"p",` + stages + `,"stage":[{"name":"dev"},{"name":"prod"}]}`,
		"build twice":       `{"pipeline":"p","build":{"dockerfile":"Dockerfile"},"build":{"check":"image"},` + stages + `}`,
		"step twice":        `{"pipeline":"p","stage":[{"name":"dev","check":"image","check":"image"}]}`,
		"folded long s":     `{"pipeline":"p","\u017ftage":[{"name":"dev"}]}`,
		"key with capitals": `{"Pipeline":"p","stage":[{"name":"dev"}]}`,
	} {
		if got, err := DecodeProject([]byte(raw)); err == nil {
			t.Errorf("%s: accepted as %+v", name, got)
		}
	}
	if _, err := DecodeTemplate([]byte(`{"stage":[{"name":"dev","healthy_for":{"min":"5m","max":"9m","max":"90m"}}]}`)); err == nil {
		t.Error("a limit written twice was accepted")
	}
}

// The schema refuses these, so the package must too.
func TestRuleFormsMatchTheSchema(t *testing.T) {
	for _, form := range []string{
		`{"min":"5m","max":"9m","any":false}`, `{"any":true,"one_of":[]}`, `{"one_of":[]}`, `{"any":"true"}`, `{}`, `[]`, `5`,
	} {
		if _, err := DecodeTemplate([]byte(`{"build":{"dockerfile":` + form + `,"check":"image"},"stage":[{"name":"dev"}]}`)); err == nil {
			t.Errorf("%s: accepted", form)
		}
	}
	tpl, err := DecodeTemplate([]byte(`{"stage":[{"name":"dev","check":{"one_of":["image"]}}]}`))
	if err == nil && tpl.Problems() == nil {
		t.Error("a list of checks was accepted")
	}
}

func TestSeconds(t *testing.T) {
	for in, want := range map[string]int64{"1s": 1, "300s": 300, "5m": 300, "2h": 7200, "999999h": 3599996400} {
		if got, ok := Seconds(in); !ok || got != want {
			t.Errorf("%s: %d %v", in, got, ok)
		}
	}
	for _, in := range []string{"", "5", "0m", "05m", "5d", "-5m", "5m ", "5m\n", "1.5h", "999999999999h"} {
		if _, ok := Seconds(in); ok {
			t.Errorf("%q accepted", in)
		}
	}
}

func TestTemplateProblems(t *testing.T) {
	for name, c := range map[string]struct{ raw, field, message string }{
		"no stages":       {`{"stage":[]}`, "stage", "a service pipeline needs at least one stage"},
		"stage twice":     {`{"stage":[{"name":"dev"},{"name":"dev"}]}`, "stage.dev", "stage is declared twice"},
		"late check":      {`{"stage":[{"name":"dev"},{"name":"prod","check":"image"}]}`, "stage.prod.check", "only the first stage can run a check"},
		"unknown check":   {`{"stage":[{"name":"dev","check":"script"}]}`, "stage.dev.check", `the only check is "image"`},
		"range backwards": {`{"stage":[{"name":"dev","healthy_for":{"min":"30m","max":"5m"}}]}`, "stage.dev.healthy_for", `min "30m" is above max "5m"`},
		"range elsewhere": {`{"stage":[{"name":"dev","approval":{"min":"5m","max":"9m"}}]}`, "stage.dev.approval", "only healthy_for takes min and max"},
		"any elsewhere":   {`{"stage":[{"name":"dev","healthy_for":{"any":true}}]}`, "stage.dev.healthy_for", "only dockerfile takes any"},
		"bad duration":    {`{"stage":[{"name":"dev","healthy_for":"soon"}]}`, "stage.dev.healthy_for", `"soon" is not a duration such as 5m`},
		"bad choice":      {`{"stage":[{"name":"dev","healthy_for":{"one_of":["5m","soon"]}}]}`, "stage.dev.healthy_for", `"soon" is not a duration such as 5m`},
		"choice twice":    {`{"stage":[{"name":"dev","approval":{"one_of":["a","a"]}}]}`, "stage.dev.approval", `"a" is listed twice`},
		"bad dockerfile":  {`{"build":{"dockerfile":"../Dockerfile","check":"image"},"stage":[{"name":"dev"}]}`, "build.dockerfile", `"../Dockerfile" is not a path inside the repository`},
		"half a build":    {`{"build":{"dockerfile":{"any":true}},"stage":[{"name":"dev"}]}`, "build", `missing "check"`},
	} {
		tpl, err := DecodeTemplate([]byte(c.raw))
		if err != nil {
			t.Errorf("%s: %v", name, err)
			continue
		}
		if got := tpl.Problems(); len(got) != 1 || got[0] != (Problem{c.field, c.message}) {
			t.Errorf("%s: %+v", name, got)
		}
	}
}
