package gpu

import (
	"bytes"
	"errors"
	"fmt"
	"reflect"
	"slices"
)

// VerifyGrant checks two distinct signatures. An approval cannot be used as
// a spending credential. The admission cutoff applies only to acceptance.
func (p Policy) VerifyGrant(s Submission, g Grant, accepted, now int64) error {
	d := g.Decision
	sig := d.Signature
	d.Signature = nil
	if !Label.MatchString(s.Request) || !Label.MatchString(d.ID) || p.Revoked[d.ID] || d.Project != p.Binding.Project ||
		d.Job != s.Plan.Choice.Job || d.Request != s.Request ||
		d.Plan != Hash(s.Plan) || !d.Approved || !p.Allows(p.Approvers, d.Actor) || !valid(p.People[d.Actor].Key, "approval", d, sig) {
		return errors.New("approval_required")
	}
	if d.At <= 0 || d.At < s.Plan.Price.At || d.Before != d.At+p.Binding.Window || accepted < d.At || accepted >= d.Before || accepted > now {
		return errors.New("approval_expired")
	}
	sig = g.Signature
	g.Signature = nil
	if bytes.Equal(p.People[d.Actor].Key, p.SpendKey) || g.Until <= now || g.Amount < s.Plan.Exposure || g.Amount > s.Plan.Price.Allowance || !valid(p.SpendKey, "spend", g, sig) {
		return errors.New("spend_denied")
	}
	return nil
}

func (p Policy) VerifyReview(r Receipt, v Review, cp Checkpoint, provider string, used, now int64) error {
	sig := v.Signature
	v.Signature = nil
	if !p.Allows(p.Reviewers, v.Actor) || !valid(p.People[v.Actor].Key, "review", v, sig) || v.Operation != r.ID ||
		v.Project != r.Plan.Binding.Project || v.Plan != r.Digest || v.Config != r.Plan.EffectiveHash || v.Provider != provider ||
		provider == "" || v.Checkpoint != cp || v.Version < 1 || v.Next != 2 ||
		v.Remaining != r.Plan.Compute-used || v.Deadline != r.Deadline || v.At < r.Accepted || v.At > now || now >= r.Deadline ||
		r.Plan.Qualification() || r.Plan.Profile.Market != "on-demand" {
		return errors.New("invalid_recovery_approval")
	}
	return nil
}

// Consistent checks the admission envelope even for offline readers. The
// installation must additionally verify both signatures and live authority.
func (r Receipt) Consistent() bool {
	v, d := r.Plan, r.Grant.Decision
	return Label.MatchString(r.ID) && Label.MatchString(r.Request) && r.Submitter != "" && r.QueuePosition > 0 && r.SlotLimit > 0 &&
		r.Digest == Hash(v) && r.Deadline == r.Accepted+v.Wall && r.Deadline > r.Accepted && r.Order > 0 &&
		d.Project == v.Binding.Project && d.Request == r.Request && d.Job == v.Choice.Job && d.Plan == r.Digest && d.Approved &&
		d.At > 0 && d.At <= r.Accepted && r.Accepted < d.Before && d.Before == d.At+v.Binding.Window &&
		r.Grant.Until > r.Accepted && r.Grant.Amount >= v.Exposure && r.Grant.Amount <= v.Price.Allowance
}

func (p Policy) Eligible(r Receipt, now int64) error {
	v := r.Plan
	// A higher current retry ceiling never changes an already admitted count.
	if a := p.Profiles[v.Profile.Name]; !v.Qualification() && a.Retries != nil && v.Profile.Retries != nil && *a.Retries > *v.Profile.Retries {
		a.Retries = v.Profile.Retries
		profiles := make(map[string]Profile, len(p.Profiles))
		for k, other := range p.Profiles {
			profiles[k] = other
		}
		profiles[a.Name] = a
		p.Profiles = profiles
	}
	if !r.Consistent() || p.Revoked[r.ID] || !slices.Contains(p.People[r.Submitter].Jobs, v.Choice.Job) {
		return errors.New("invalid_admission")
	}
	if err := p.VerifyPlan(v, now); err != nil {
		return err
	}
	return p.VerifyGrant(Submission{r.Request, v}, r.Grant, r.Accepted, now)
}

// Start checks the exact authorization again at actual startup. Its result
// can only reduce the original running timeout.
func (p Policy) Start(r Receipt, a Attempt, now int64) (int64, error) {
	if err := p.Eligible(r, now); err != nil {
		return 0, err
	}
	v := r.Plan
	b := v.Binding
	until := min(r.Grant.Until, r.Deadline, v.Price.Until)
	budget := min(v.Compute-a.Used, until-a.Created)
	timeout := min(a.Timeout, until-now-b.Margin)
	if a.Ordinal < 1 || a.Used < 0 || a.Created < r.Accepted || a.Created > now || a.Reserved != budget || a.Cutoff != until ||
		a.Timeout != budget-b.Margin || timeout < b.Minimum ||
		(a.Ordinal == 1) != (a.Predecessor == "") || (a.Ordinal == 1) != (a.Restore == nil) || a.Ordinal == 1 && (a.Used != 0 || a.Review != nil) {
		return 0, errors.New("invalid_reservation")
	}
	if cp := a.Restore; cp != nil {
		if cp.Ordinal < 1 || cp.Ordinal >= a.Ordinal || cp.Step < 1 || !cp.Manifest.Valid(r.CheckpointPrefix(cp.Ordinal)) {
			return 0, errors.New("invalid_checkpoint")
		}
		switch {
		case v.Qualification():
			if a.Review != nil || a.Ordinal != 2 || a.HostA == "" || !digest.MatchString(a.Reference) || cp.Step+1 != b.Trainer.Next {
				return 0, errors.New("invalid_phase")
			}
		case v.Profile.Market == "spot":
			if a.Review != nil || int64(a.Ordinal) > v.Retries+1 {
				return 0, errors.New("retry_limit_reached")
			}
		default:
			if a.Ordinal != 2 || a.Review == nil || p.VerifyReview(r, *a.Review, *cp, a.Predecessor, a.Used, now) != nil {
				return 0, errors.New("review_required")
			}
		}
	}
	return timeout, nil
}

func (r Receipt) CheckpointPrefix(n int) string {
	b := r.Plan.Binding
	k := b.Checkpoints
	if r.Plan.Qualification() {
		k = b.Scratch
	}
	return fmt.Sprintf("%s/%s/%d/", k, r.ID, n)
}

func (r Receipt) OutputPrefix(n int) string {
	if r.Plan.Qualification() {
		return ""
	}
	return fmt.Sprintf("%s/%s/%d/", r.Plan.Binding.Output, r.ID, n)
}

func (r Receipt) Scope() Scope {
	return Scope{r.Plan.Binding.Project, r.ID, r.Grant.Decision.ID, r.Digest}
}

func (r Receipt) Launch(a Attempt) Request {
	b := r.Plan.Binding
	key := Sum([]byte(fmt.Sprintf("%s/%s/%d", b.Project, r.Grant.Decision.ID, a.Ordinal)))
	return Request{Project: b.Project, Operation: r.ID, Correlation: key, Grant: r.Grant.Decision.ID,
		Plan: r.Digest, Name: "gpu-" + key[7:39], Region: b.Region, AccountID: b.AccountID, Profile: r.Plan.Profile, Attempt: a,
		Inputs: Hash(r.Inputs(a)), Outputs: r.OutputPrefix(a.Ordinal), Recovery: r.CheckpointPrefix(a.Ordinal)}
}

func (r Receipt) Provenance(m Manifest) bool {
	v := r.Plan
	return m.Scope == r.Scope() && m.Image == v.Binding.Trainer.Image && m.Config == v.EffectiveHash && m.Plan == r.Digest && m.Dataset == Hash(v.Manifest)
}

func (result Result) Check(raw []byte) error {
	r := result.Receipt
	o := result.Manifest
	v := r.Plan
	prefix := r.OutputPrefix(result.Ordinal)
	var m Manifest
	if !r.Consistent() || v.Qualification() || result.Ordinal <= 0 ||
		(result.Ordinal == 1) != (result.Parent == "") || result.Ordinal > 1 && !digest.MatchString(result.Parent) ||
		v.Profile.Market == "spot" && int64(result.Ordinal) > 1+v.Retries || v.Profile.Market == "on-demand" && result.Ordinal > 2 || !o.Valid(prefix) ||
		o.Key != prefix+"manifest.json" || o.Role != "model-manifest" || o.SHA256 != Sum(raw) || o.Bytes != int64(len(raw)) || Decode(raw, &m) != nil ||
		!r.Provenance(m) || m.Ordinal != result.Ordinal || m.Parent != result.Parent ||
		m.Format != v.Binding.Trainer.ModelFormat || !m.Checks["load"] || !m.Checks["compatibility"] || !reflect.DeepEqual(m.Parts, result.Parts) {
		return errors.New("unverified_result")
	}
	for _, ok := range m.Checks {
		if !ok {
			return errors.New("failed_check")
		}
	}
	return Inventory(m.Parts, v.Binding.Trainer.Results, prefix)
}
