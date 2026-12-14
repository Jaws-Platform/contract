// Package pipeline decides whether a project's pipeline fits the owner's
// template, names the result by digest, and defines the approval a person
// signs. Core, Beacon and the Worker share it.
package pipeline

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"regexp"
	"strconv"
)

// Problem is one thing wrong with a file. Field is relative to the pipeline
// block, such as "stage.prod.healthy_for", or "" for the block itself.
type Problem struct{ Field, Message string }

// Rule is one template value. Exactly one form is set.
type Rule struct {
	Value    string   // fixed
	OneOf    []string // allowed values
	Min, Max string   // duration range, both ends included
	Any      bool     // any valid value
}

// TemplateBuild is the build block of a template.
type TemplateBuild struct {
	Dockerfile *Rule `json:"dockerfile,omitempty"`
	Check      *Rule `json:"check,omitempty"`
}

// TemplateStage is one stage of a template. A nil step is not part of it.
type TemplateStage struct {
	Name       string `json:"name"`
	Approval   *Rule  `json:"approval,omitempty"`
	Check      *Rule  `json:"check,omitempty"`
	HealthyFor *Rule  `json:"healthy_for,omitempty"`
}

// Template is the owner's service pipeline.
type Template struct {
	Build  *TemplateBuild  `json:"build,omitempty"`
	Stages []TemplateStage `json:"stage"`
}

// Build is the build block of a project. An empty value was not written.
type Build struct {
	Dockerfile string `json:"dockerfile,omitempty"`
	Check      string `json:"check,omitempty"`
}

// Stage is one stage of a project. An empty step was not written.
type Stage struct {
	Name       string `json:"name"`
	Approval   string `json:"approval,omitempty"`
	Check      string `json:"check,omitempty"`
	HealthyFor string `json:"healthy_for,omitempty"`
}

// Project is the pipeline a project wrote out in one deployment.
type Project struct {
	Pipeline string  `json:"pipeline"`
	Build    *Build  `json:"build,omitempty"`
	Stages   []Stage `json:"stage"`
}

const imageCheck = "image"

var (
	durationForm = regexp.MustCompile(`^[1-9][0-9]{0,5}[smh]$`)
	keyForm      = regexp.MustCompile(`^[a-z_]+$`)
	nameForm     = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]*$`)
	pathForm     = regexp.MustCompile(`^[A-Za-z0-9._][A-Za-z0-9._/-]*$`)
)

// Seconds returns the length of a duration such as "90s", "5m" or "2h".
func Seconds(duration string) (int64, bool) {
	if !durationForm.MatchString(duration) {
		return 0, false
	}
	last := len(duration) - 1
	n, err := strconv.ParseInt(duration[:last], 10, 64)
	if err != nil {
		return 0, false
	}
	return n * map[byte]int64{'s': 1, 'm': 60, 'h': 3600}[duration[last]], true
}

// DecodeTemplate reads normalized JSON strictly. Call Problems on the result
// to learn whether the template is usable.
func DecodeTemplate(raw []byte) (Template, error) {
	var t Template
	err := decode(raw, &t)
	return t, err
}

// DecodeProject reads normalized JSON strictly.
func DecodeProject(raw []byte) (Project, error) {
	var p Project
	err := decode(raw, &p)
	return p, err
}

func decode(raw []byte, out any) error {
	var whole json.RawMessage
	if err := json.Unmarshal(raw, &whole); err != nil { // refuses trailing data
		return err
	}
	if err := written(json.NewDecoder(bytes.NewReader(raw))); err != nil {
		return err
	}
	return closed(raw, out)
}

func closed(raw []byte, out any) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if err := d.Decode(out); err != nil {
		return err
	}
	if _, err := d.Token(); err != io.EOF {
		return errors.New("unexpected data after the JSON value")
	}
	return nil
}

// written reads one value and refuses what the typed decoder would quietly
// merge, match to another field or treat as absent: a key written twice, a key
// in another case, null and the empty string.
func written(d *json.Decoder) error {
	token, err := d.Token()
	if err != nil {
		return err
	}
	switch token {
	case nil:
		return errors.New("null is not a value")
	case "":
		return errors.New("a value is empty")
	case json.Delim('['):
		for d.More() {
			if err := written(d); err != nil {
				return err
			}
		}
		_, err = d.Token()
	case json.Delim('{'):
		seen := map[string]bool{}
		for d.More() {
			token, err := d.Token()
			if err != nil {
				return err
			}
			key, _ := token.(string)
			switch {
			case !keyForm.MatchString(key):
				return fmt.Errorf("unknown field %q", key)
			case seen[key]:
				return fmt.Errorf("field %q is written twice", key)
			}
			seen[key] = true
			if err := written(d); err != nil {
				return fmt.Errorf("%s: %w", key, err)
			}
		}
		_, err = d.Token()
	}
	return err
}

type ruleForm struct {
	Min   string   `json:"min,omitempty"`
	Max   string   `json:"max,omitempty"`
	OneOf []string `json:"one_of,omitempty"`
	Any   bool     `json:"any,omitempty"`
}

// MarshalJSON writes the form the rule was read from.
func (r Rule) MarshalJSON() ([]byte, error) {
	if r.Value != "" {
		return json.Marshal(r.Value)
	}
	return json.Marshal(ruleForm{Min: r.Min, Max: r.Max, OneOf: r.OneOf, Any: r.Any})
}

// UnmarshalJSON reads a literal or exactly one of the other forms.
func (r *Rule) UnmarshalJSON(raw []byte) error {
	if len(raw) > 0 && raw[0] == '"' {
		*r = Rule{}
		return json.Unmarshal(raw, &r.Value)
	}
	var form ruleForm
	if err := closed(raw, &form); err != nil {
		return err
	}
	// Judge the members that are present, as the schema does, not their values.
	var present map[string]json.RawMessage
	if err := json.Unmarshal(raw, &present); err != nil {
		return err
	}
	limits := len(present) == 2 && form.Min != "" && form.Max != ""
	single := len(present) == 1 && (len(form.OneOf) > 0 || form.Any)
	if !limits && !single {
		return errors.New("expected a value, min and max, one_of, or any = true")
	}
	*r = Rule{Min: form.Min, Max: form.Max, OneOf: form.OneOf, Any: form.Any}
	return nil
}

// valueKind says what a field's values look like.
type valueKind int

const (
	pathValue valueKind = iota
	checkValue
	nameValue
	durationValue
)

// invalid returns why value is not of this kind, or "".
func (k valueKind) invalid(value string) string {
	switch k {
	case pathValue:
		if !pathForm.MatchString(value) || !fs.ValidPath(value) || value == "." {
			return fmt.Sprintf("%q is not a path inside the repository", value)
		}
	case checkValue:
		if value != imageCheck {
			return fmt.Sprintf("the only check is %q", imageCheck)
		}
	case nameValue:
		if !nameForm.MatchString(value) {
			return fmt.Sprintf("%q is not a name", value)
		}
	case durationValue:
		if _, ok := Seconds(value); !ok {
			return fmt.Sprintf("%q is not a duration such as 5m", value)
		}
	}
	return ""
}

func (r Rule) problem(kind valueKind) string {
	switch {
	case r.Any:
		if kind != pathValue {
			return "only dockerfile takes any"
		}
		return ""
	case r.Min != "":
		if kind != durationValue {
			return "only healthy_for takes min and max"
		}
		low, lowOK := Seconds(r.Min)
		high, highOK := Seconds(r.Max)
		switch {
		case !lowOK:
			return kind.invalid(r.Min)
		case !highOK:
			return kind.invalid(r.Max)
		case low > high:
			return fmt.Sprintf("min %q is above max %q", r.Min, r.Max)
		}
		return ""
	case len(r.OneOf) > 0:
		if kind == checkValue {
			return fmt.Sprintf("the only check is %q", imageCheck)
		}
		seen := map[string]bool{}
		for _, value := range r.OneOf {
			if message := kind.invalid(value); message != "" {
				return message
			}
			if seen[value] {
				return fmt.Sprintf("%q is listed twice", value)
			}
			seen[value] = true
		}
		return ""
	}
	return kind.invalid(r.Value)
}

// Problems returns what makes a template unusable, or nil. The owner's tools
// report these, so that no project has to.
func (t Template) Problems() []Problem {
	var found []Problem
	add := func(field, message string) {
		if message != "" {
			found = append(found, Problem{field, message})
		}
	}
	rule := func(field string, r *Rule, kind valueKind) {
		if r != nil {
			add(field, r.problem(kind))
		}
	}
	if t.Build != nil {
		if t.Build.Dockerfile == nil {
			add("build", `missing "dockerfile"`)
		}
		if t.Build.Check == nil {
			add("build", `missing "check"`)
		}
		rule("build.dockerfile", t.Build.Dockerfile, pathValue)
		rule("build.check", t.Build.Check, checkValue)
	}
	if len(t.Stages) == 0 {
		add("stage", "a service pipeline needs at least one stage")
	}
	seen := map[string]bool{}
	for i, stage := range t.Stages {
		field := "stage." + stage.Name
		if seen[stage.Name] {
			add(field, "stage is declared twice")
			continue
		}
		seen[stage.Name] = true
		if stage.Name == "" || !nameForm.MatchString(stage.Name) {
			add("stage", nameValue.invalid(stage.Name))
			continue
		}
		rule(field+".approval", stage.Approval, nameValue)
		if i > 0 && stage.Check != nil {
			add(field+".check", "only the first stage can run a check")
		} else {
			rule(field+".check", stage.Check, checkValue)
		}
		rule(field+".healthy_for", stage.HealthyFor, durationValue)
	}
	return found
}
