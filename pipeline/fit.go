package pipeline

import (
	"fmt"
	"slices"
	"strings"
)

// Fit compares a project's pipeline with the owner's template. name is the
// pipeline the owner bound to the deployment. The result is nil when the
// project fits. Otherwise it lists every problem: the pipeline's name, the
// build, the order of the stages, each template stage in the template's order,
// and then stages the template lacks. For a template that is itself unusable it
// lists only the template's Problems, which are the owner's to fix.
func Fit(name string, t Template, p Project) []Problem {
	if problems := t.Problems(); problems != nil {
		return problems
	}
	var f fit
	if p.Pipeline != name {
		f.add("pipeline", "%q is not the pipeline bound to this deployment, %q", p.Pipeline, name)
	}
	f.build(t.Build, p.Build)
	f.stages(t.Stages, p.Stages)
	return f.problems
}

type fit struct{ problems []Problem }

func (f *fit) add(field, format string, args ...any) {
	f.problems = append(f.problems, Problem{field, fmt.Sprintf(format, args...)})
}

func (f *fit) build(t *TemplateBuild, p *Build) {
	switch {
	case t == nil && p == nil:
	case t == nil:
		f.add("build", "the template has no build block")
	case p == nil:
		f.add("build", "missing block; the template requires it")
	default:
		f.buildValue("dockerfile", t.Dockerfile, p.Dockerfile, pathValue)
		f.buildValue("check", t.Check, p.Check, checkValue)
	}
}

func (f *fit) buildValue(name string, rule *Rule, value string, kind valueKind) {
	if value == "" {
		f.add("build", "missing %q; %s", name, rule.expects())
		return
	}
	f.value("build."+name, rule, value, kind)
}

func (f *fit) stages(template []TemplateStage, project []Stage) {
	written := map[string]Stage{}
	repeated := map[string]bool{}
	var names []string
	for _, stage := range project {
		if _, ok := written[stage.Name]; ok {
			repeated[stage.Name] = true
			continue
		}
		written[stage.Name] = stage
		names = append(names, stage.Name)
	}

	var order, common []string
	for _, stage := range template {
		order = append(order, stage.Name)
		if _, ok := written[stage.Name]; ok {
			common = append(common, stage.Name)
		}
	}
	known := slices.DeleteFunc(slices.Clone(names), func(name string) bool { return !slices.Contains(order, name) })
	if !slices.Equal(known, common) {
		f.add("stage", "stages are in the order %s; the template's order is %s",
			strings.Join(known, ", "), strings.Join(order, ", "))
	}

	for i, want := range template {
		got, ok := written[want.Name]
		switch {
		case !ok && i == 0:
			f.add("stage."+want.Name, "missing stage; the template requires it first")
		case !ok:
			f.add("stage."+want.Name, "missing stage; the template requires it after %q", template[i-1].Name)
		case repeated[want.Name]:
			f.add("stage."+want.Name, "stage is declared twice")
		default:
			f.step(want.Name, "approval", want.Approval, got.Approval, nameValue)
			f.step(want.Name, "check", want.Check, got.Check, checkValue)
			f.step(want.Name, "healthy_for", want.HealthyFor, got.HealthyFor, durationValue)
		}
	}
	for _, name := range names {
		switch {
		case slices.Contains(order, name):
		case !nameForm.MatchString(name):
			f.add("stage", "%q is not a name", name)
		default:
			f.add("stage."+name, "the template has no stage %q", name)
		}
	}
}

func (f *fit) step(stage, name string, rule *Rule, value string, kind valueKind) {
	field := "stage." + stage
	switch {
	case rule == nil && value == "":
	case rule == nil:
		f.add(field+"."+name, "the template has no %s step in stage %q", name, stage)
	case value == "":
		f.add(field, "missing step %q; %s", name, rule.expects())
	default:
		f.value(field+"."+name, rule, value, kind)
	}
}

func (f *fit) value(field string, rule *Rule, value string, kind valueKind) {
	if message := kind.invalid(value); message != "" {
		f.add(field, "%s", message)
		return
	}
	same := func(allowed string) bool {
		if kind == durationValue {
			a, _ := Seconds(allowed)
			b, _ := Seconds(value)
			return a == b
		}
		return allowed == value
	}
	switch {
	case rule.Any:
	case rule.Min != "":
		low, _ := Seconds(rule.Min)
		high, _ := Seconds(rule.Max)
		switch n, _ := Seconds(value); {
		case n < low:
			f.add(field, "%q is below the template's range, %s to %s", value, rule.Min, rule.Max)
		case n > high:
			f.add(field, "%q is above the template's range, %s to %s", value, rule.Min, rule.Max)
		}
	case len(rule.OneOf) > 0:
		if !slices.ContainsFunc(rule.OneOf, same) {
			f.add(field, "%q is not one of %s", value, quotedList(rule.OneOf))
		}
	case !same(rule.Value):
		f.add(field, "%q must be %q", value, rule.Value)
	}
}

// expects describes a rule to someone who left the value out.
func (r *Rule) expects() string {
	switch {
	case r.Any:
		return "the template allows any path inside the repository"
	case r.Min != "":
		return fmt.Sprintf("the template allows %s to %s", r.Min, r.Max)
	case len(r.OneOf) > 0:
		return "the template allows one of " + quotedList(r.OneOf)
	}
	return fmt.Sprintf("the template requires %q", r.Value)
}

func quotedList(values []string) string {
	quoted := make([]string, len(values))
	for i, value := range values {
		quoted[i] = fmt.Sprintf("%q", value)
	}
	return strings.Join(quoted, ", ")
}
