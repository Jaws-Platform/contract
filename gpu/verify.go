package gpu

import (
	"bytes"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"math"
	"reflect"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"
)

var Label = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$`)
var digest = regexp.MustCompile(`^sha256:[a-f0-9]{64}$`)
var commit = regexp.MustCompile(`^[a-f0-9]{40}$`)
var account = regexp.MustCompile(`^[0-9]{12}$`)
var definition = regexp.MustCompile(`^[A-Za-z0-9_-]+:[1-9][0-9]*$`)

func Bytes(v any) []byte {
	b, err := json.Marshal(v)
	if err != nil {
		panic(err)
	}
	return b
}

func Sum(b []byte) string { return fmt.Sprintf("sha256:%x", sha256.Sum256(b)) }
func Hash(v any) string   { return Sum(Bytes(v)) }

// Decode rejects duplicate keys (also case aliases), trailing input and unknown fields.
func Decode(b []byte, out any) error {
	if bytes.Equal(bytes.TrimSpace(b), []byte("null")) || !utf8.Valid(b) || len(b) > 8<<20 {
		return errors.New("invalid record size or encoding")
	}
	d := json.NewDecoder(bytes.NewReader(b))
	d.UseNumber()
	var scan func(int) error
	scan = func(depth int) error {
		if depth > 48 {
			return errors.New("excessive nesting")
		}
		t, e := d.Token()
		if e != nil {
			return e
		}
		if t == json.Delim('{') || t == json.Delim('[') {
			seen := map[string]bool{}
			for d.More() {
				if t == json.Delim('{') {
					k, e := d.Token()
					if e != nil {
						return e
					}
					key, ok := k.(string)
					// Match encoding/json's Unicode fold, including long s.
					key = strings.Map(func(r rune) rune {
						for next := unicode.SimpleFold(r); next > r; next = unicode.SimpleFold(r) {
							r = next
						}
						return r
					}, key)
					if !ok || seen[key] {
						return errors.New("duplicate key")
					}
					seen[key] = true
				}
				if e := scan(depth + 1); e != nil {
					return e
				}
			}
			_, e = d.Token()
		}
		return e
	}
	if e := scan(0); e != nil {
		return e
	}
	if _, e := d.Token(); e != io.EOF {
		return errors.New("trailing input")
	}
	d = json.NewDecoder(bytes.NewReader(b))
	d.DisallowUnknownFields()
	return d.Decode(out)
}

func Signed(domain string, v any) []byte {
	return append([]byte("jaws/gpu/v1/"+domain+"\n"), Bytes(v)...)
}

func valid(key []byte, domain string, v any, sig []byte) bool {
	return len(key) == ed25519.PublicKeySize && ed25519.Verify(key, Signed(domain, v), sig)
}

func (e Enrollment) Verify(root []byte) error {
	if !valid(root, "enrollment", e.Policy, e.Signature) || !e.Policy.separateKeys(root) {
		return errors.New("untrusted_enrollment")
	}
	return nil
}

// A domain separator does not prevent someone holding a reused private key
// from signing in another role. One principal can still have several grants.
// Unsigned enrollment compilation checks the directory before a root is known.
func (p Policy) separateKeys(root []byte) bool {
	seen := map[string]bool{string(root): true}
	add := func(key []byte) bool {
		if len(key) != ed25519.PublicKeySize || seen[string(key)] {
			return false
		}
		seen[string(key)] = true
		return true
	}
	if !add(p.SpendKey) || !add(p.ProofKey) {
		return false
	}
	for _, person := range p.People {
		if person.Worker && person.Human || len(person.Key) != 0 && !add(person.Key) {
			return false
		}
	}
	return true
}

func (p Policy) Allows(a Access, id string) bool {
	person, ok := p.People[id]
	if !ok || !person.Human || id == "" || len(person.Key) != 32 {
		return false
	}
	if slices.Contains(a.Users, id) {
		return true
	}
	for _, g := range a.Groups {
		if g != "" && slices.Contains(person.Groups, g) {
			return true
		}
	}
	return false
}

func (p Policy) Scope() string {
	b := p.Binding
	return Hash(struct {
		Target, Scratch, Issuer string
		Trainer                 Trainer
		Assigned                Profile
	}{b.DispatchTarget(), b.Scratch, b.Issuer, b.Trainer, p.TestProfile})
}

func (p Policy) VerifyPass(v *Pass, now int64) error {
	if v == nil {
		return errors.New("restore_proof_missing")
	}
	x := *v
	x.Signature = nil
	if !valid(p.ProofKey, "restore", x, v.Signature) || p.Revoked[x.Operation] || !Label.MatchString(x.Operation) || x.Scope != p.Scope() ||
		x.ProviderA == "" || x.ProviderB == "" || x.ProviderA == x.ProviderB || !x.Passed || !x.Negative || x.HostA == "" || x.HostB == "" || x.HostA == x.HostB || !digest.MatchString(x.Reference) || x.Reference != x.Restored ||
		!x.Evidence.Valid(p.Binding.Scratch+"/"+x.Operation+"/2/") || x.Evidence.Role != "evidence" ||
		x.Next != p.Binding.Trainer.Next || x.Completed <= 0 || x.Completed > now || !x.Checkpoint.Valid(p.Binding.Scratch+"/"+x.Operation+"/1/") {
		return errors.New("invalid_restore_proof")
	}
	return nil
}

func Path(s string) bool { return s != "." && fs.ValidPath(s) && !strings.ContainsAny(s, "\\\x00\r\n") }
func (o Object) Valid(prefix string) bool {
	return Label.MatchString(o.Role) && Path(o.Key) && strings.HasPrefix(o.Key, prefix) && o.Version != "" && o.Version != "null" && strings.TrimSpace(o.Version) == o.Version &&
		!strings.ContainsAny(o.Version, "\x00\r\n") && digest.MatchString(o.SHA256) && o.Bytes > 0 && o.Bytes <= 1<<40
}

func Inventory(parts []Object, roles map[string]int, prefix string) error {
	counts := map[string]int{}
	seen := map[string]bool{}
	for _, o := range parts {
		if !o.Valid(prefix) || seen[o.Key] {
			return errors.New("invalid_object_version")
		}
		seen[o.Key] = true
		counts[o.Role]++
	}
	if len(roles) == 0 || !reflect.DeepEqual(roles, counts) {
		return errors.New("invalid_inventory")
	}
	return nil
}

func (s Schema) check(values map[string]float64) bool {
	if s.Type != "object" || s.Additional || len(values) == 0 || len(values) != len(s.Required) || len(values) != len(s.Properties) {
		return false
	}
	for k, v := range values {
		f, ok := s.Properties[k]
		if !ok || !slices.Contains(s.Required, k) || !Label.MatchString(k) || v < f.Minimum || v > f.Maximum || math.Abs(v) > 1<<53-1 ||
			!(f.Type == "number" || f.Type == "integer" && math.Trunc(v) == v) {
			return false
		}
	}
	return true
}

// Compare decimal values before accepting float64 normalization. For
// example, 128.00000000000001 must not enter an integer-only experiment
// as 128. Keep equivalent spellings such as 0.50 and 5e-1 interchangeable.
// Inputs here are JSON numbers already checked by Decode.
func decimal(s string) (string, int64, bool) {
	var power int64
	if i := strings.IndexAny(s, "eE"); i >= 0 {
		var err error
		power, err = strconv.ParseInt(s[i+1:], 10, 32)
		if err != nil {
			return "", 0, false
		}
		s = s[:i]
	}
	// The parser preserves the sign. Only the magnitude can lose precision.
	s = strings.TrimPrefix(s, "-")
	if a, b, ok := strings.Cut(s, "."); ok {
		power -= int64(len(b))
		s = a + b
	}
	s = strings.TrimLeft(s, "0")
	if s == "" {
		return "0", 0, true
	}
	sig := strings.TrimRight(s, "0")
	return sig, power + int64(len(s)-len(sig)), true
}

func exactNumber(raw json.RawMessage) (float64, bool) {
	var f float64
	if string(raw) == "null" || json.Unmarshal(raw, &f) != nil || math.IsInf(f, 0) || math.IsNaN(f) {
		return 0, false
	}
	before, a, ok := decimal(string(raw))
	after, b, _ := decimal(strconv.FormatFloat(f, 'g', -1, 64))
	return f, ok && before == after && a == b
}

func resolve(n *int64, max, low int64) (int64, error) {
	if n == nil {
		n = &max
	}
	if *n < low || *n > max {
		return 0, errors.New("limit_out_of_range")
	}
	return *n, nil
}

func (p Policy) profile(name string, qualify bool) (Profile, error) {
	a := p.Profiles[name]
	if qualify {
		a = p.TestProfile
	}
	b := p.Binding
	if !Label.MatchString(name) || a.Name != name || a.Revision == "" || a.Runtime != b.Trainer.Runtime ||
		a.Image != b.Trainer.Image || !Label.MatchString(a.Queue) || !Label.MatchString(a.Role) || !Label.MatchString(a.Instance) ||
		!definition.MatchString(a.Definition) || len(a.Environments) == 0 || a.NativeAttempts != 1 || a.GPUs != 1 || a.CPU <= 0 ||
		a.MemoryMiB <= 0 || a.DiskGiB <= 0 ||
		a.Wall <= 0 || a.Wall > 1<<30 || a.Compute <= 0 || a.Compute > 1<<30 || (a.Market != "on-demand" && a.Market != "spot") ||
		(qualify || a.Market == "on-demand") && a.Retries != nil ||
		a.Market == "spot" && !qualify && (a.Retries == nil || *a.Retries < 0 || *a.Retries > 1<<30) {
		return a, errors.New("invalid_profile")
	}
	for _, e := range a.Environments {
		if e != "ec2/"+a.Market+"/"+a.Instance {
			return a, errors.New("mixed_capacity")
		}
	}
	return a, nil
}

// Resolve is deterministic. All assertions about builds, reviewed commits,
// placement and dataset membership come from the protected enrollment.
func (p Policy) Resolve(s Selection, proof *Pass, now int64) (Plan, error) {
	b := p.Binding
	t := b.Trainer
	var v Plan
	if !p.separateKeys(nil) {
		return v, errors.New("invalid_gpu_authority")
	}
	if !Label.MatchString(b.Project) || !Label.MatchString(b.Qualify) || !Label.MatchString(b.Train) || b.Train == b.Qualify ||
		b.Issuer == "" || b.Repository == "" || b.Region == "" || !account.MatchString(b.AccountID) || !commit.MatchString(b.Commit) ||
		!digest.MatchString("sha256:"+b.Policy) || !digest.MatchString("sha256:"+b.ProjectRevision) || b.Window <= 0 ||
		b.Window > 1<<30 || b.Margin <= 0 || b.Minimum < 60 || b.Minimum > 1<<30 || p.Slots <= 0 || !Label.MatchString(b.Bucket) ||
		!Path(t.Entry) || !Path(t.Fixture) || !Path(t.Test) || !Label.MatchString(t.Source) || t.Runtime == "" ||
		t.Format == "" || t.ModelFormat == "" || t.Next < 2 || len(t.State) == 0 || len(t.Results) == 0 || t.SchemaDigest != Hash(t.Schema) {
		return v, errors.New("invalid_binding")
	}
	for _, h := range []string{t.Image, t.Build, t.Locks, t.Executable, t.TestDigest, t.FixtureDigest} {
		if !digest.MatchString(h) {
			return v, errors.New("invalid_build")
		}
	}
	prefixes := []string{b.Output, b.Scratch, b.Checkpoints, p.Dataset.Dataset}
	for i, k := range prefixes {
		if !Path(k) {
			return v, errors.New("invalid_storage")
		}
		for j, o := range prefixes {
			if i != j && strings.HasPrefix(k+"/", o+"/") {
				return v, errors.New("overlapping_storage")
			}
		}
	}
	q, err := p.profile(b.Assigned, true)
	if err != nil {
		return v, err
	}
	a := q
	v.Kind = "restore-qualification"
	switch s.Job {
	case b.Qualify:
		if s.Profile != "" || s.Path != "" || s.Snapshot != "" || s.Raw != nil || s.Wall != nil || s.Compute != nil || s.Retries != nil || proof != nil {
			return v, errors.New("qualification_override")
		}
	case b.Train:
		for option, value := range map[string]*int64{"retries": s.Retries, "wall_time": s.Wall, "gpu_time": s.Compute} {
			if value != nil && !slices.Contains(b.Optional, option) {
				return v, errors.New("undelegated_input")
			}
		}
		v.Kind = "gpu-training"
		if a, err = p.profile(s.Profile, false); err != nil {
			return v, err
		}
		if a.Role == q.Role || a.Definition == q.Definition {
			return v, errors.New("qualification_isolation")
		}
		if err = p.VerifyPass(proof, now); err != nil {
			return v, err
		}
		v.Proof = proof
		if !Path(s.Path) || !strings.HasPrefix(s.Path, "experiments/") || len(s.Raw) > 1<<20 || Sum(s.Raw) != p.Files[s.Path] {
			return v, errors.New("unreviewed_experiment")
		}
		var raw map[string]json.RawMessage
		if Decode(s.Raw, &raw) != nil {
			return v, errors.New("invalid_experiment")
		}
		v.Config = map[string]float64{}
		for k, n := range raw {
			f, ok := exactNumber(n)
			if !ok {
				return v, errors.New("invalid_number")
			}
			v.Config[k] = f
		}
		if !t.Schema.check(v.Config) || !t.Coverage.check(v.Config) {
			return v, errors.New("schema_or_coverage")
		}
		v.FileHash = Sum(s.Raw)
		v.EffectiveHash = Hash(v.Config)
		d := p.Dataset
		if d.ID == "" || s.Snapshot != d.ID || d.Split != "train" || d.Rows <= 0 || d.Producer == "" || p.Manifest.Role != "data-manifest" ||
			!digest.MatchString(d.Audit) || !p.Manifest.Valid(d.Dataset+"/") || p.Manifest.SHA256 != Hash(d) ||
			p.Manifest.Bytes != int64(len(Bytes(d))) || Inventory(d.Members, t.Inputs, d.Dataset+"/") != nil {
			return v, errors.New("invalid_snapshot")
		}
		v.Dataset = &d
		v.Manifest = &p.Manifest
		if a.Market == "spot" {
			if v.Retries, err = resolve(s.Retries, *a.Retries, 0); err != nil {
				return v, err
			}
		} else if s.Retries != nil {
			return v, errors.New("on_demand_retry")
		}
	default:
		return v, errors.New("unknown_job")
	}
	v.Binding = b
	v.Choice = s
	v.Profile = a
	if v.Wall, err = resolve(s.Wall, a.Wall, 1); err != nil {
		return v, err
	}
	if v.Compute, err = resolve(s.Compute, a.Compute, 1); err != nil {
		return v, err
	}
	r := p.Prices[a.Name]
	if r.Currency != "USD" || r.Source == "" || r.Exclusions == "" || r.At > now || r.At <= 0 || now >= r.Until ||
		r.Hourly <= 0 || r.Conservative < r.Hourly || r.Conservative > 1e9 || r.Hosts < 1 || r.Hosts > 10 || r.Drain < 0 || r.Drain > 86400 || v.Wall > 31536000 {
		return v, errors.New("invalid_price")
	}
	v.Price = r
	v.Estimate = Cost(v.Compute, r.Hourly)
	v.Exposure = max(v.Estimate, Cost((v.Wall+r.Drain)*r.Hosts, r.Conservative))
	if v.Exposure > r.Allowance || v.Estimate > r.Allowance {
		return v, errors.New("insufficient_allowance")
	}
	return v, nil
}

func Cost(seconds, rate int64) int64 { return (seconds*rate + 3599) / 3600 }
func (p Policy) VerifyPlan(v Plan, now int64) error {
	expected, err := p.Resolve(v.Choice, v.Proof, now)
	if err != nil {
		return err
	}
	if !reflect.DeepEqual(expected, v) {
		return errors.New("plan_mismatch")
	}
	return nil
}
