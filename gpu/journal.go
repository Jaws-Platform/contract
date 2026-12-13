package gpu

import (
	"bytes"
	"errors"
	"fmt"
)

// Journal is a primitive conditional store outside the operational database.
// Create must never replace an entry. A missing record returns fs.ErrNotExist.
// Installation credentials separate archive, cancellation and grant writers.
type Journal interface {
	Create(key string, value []byte) error
	Read(key string) ([]byte, error)
}

// HistoryJournal provides an independent, strongly consistent count for
// detecting an entire missing operation when checking a restored database.
type HistoryJournal interface {
	Journal
	ArchiveCount() (int64, error)
}

// Preserve is idempotent only for identical records. A send permission
// deliberately uses Create directly so even an identical replay is refused.
func Preserve(store Journal, key string, value []byte) error {
	if err := store.Create(key, value); err != nil {
		existing, readErr := store.Read(key)
		if readErr != nil || !bytes.Equal(value, existing) {
			return errors.New("immutable record unavailable or conflicting")
		}
	}
	return nil
}
func ArchiveKey(id string, version int64) string { return fmt.Sprintf("archive/%s/%d", id, version) }
func CancelKey(id string) string                 { return "cancel/" + id }

// These constructors produce unsigned review payloads. Issuer authentication,
// signing and explicit human decisions are separate trust boundaries.
func (s Submission) Decision(id, actor string, at int64, approved bool) Decision {
	return Decision{Project: s.Plan.Binding.Project, Job: s.Plan.Choice.Job, Request: s.Request, Plan: Hash(s.Plan),
		Actor: actor, ID: id, Approved: approved, At: at, Before: at + s.Plan.Binding.Window}
}
func (s Status) RecoveryDecision(actor string, at int64) Review {
	r := s.Receipt
	v := Review{Actor: actor, Project: r.Plan.Binding.Project, Operation: r.ID, Plan: r.Digest, Config: r.Plan.EffectiveHash,
		Provider: s.Provider, Version: s.Version, At: at, Deadline: r.Deadline, Remaining: r.Plan.Compute - s.Used, Next: s.Ordinal + 1}
	if s.Checkpoint != nil {
		v.Checkpoint = *s.Checkpoint
	}
	return v
}

// Inputs is the frozen payload exposed to the trainer. No approval, workload
// permission, directory principal or choice of provider settings travels here.
type Inputs struct {
	Project, Operation, Plan, Executable, Image string
	Ordinal                                     int
	Raw                                         []byte
	Effective                                   map[string]float64
	Dataset                                     *Snapshot
	Manifest                                    *Object
	Restore                                     *Checkpoint
	Fixture, Recovery, Output                   string
	Cutoff, Timeout                             int64
}

func (r Receipt) Inputs(a Attempt) Inputs {
	v := r.Plan
	t := v.Binding.Trainer
	x := Inputs{Project: v.Binding.Project, Operation: r.ID, Plan: r.Digest, Ordinal: a.Ordinal, Image: t.Image, Executable: t.Executable,
		Raw: v.Choice.Raw, Effective: v.Config, Dataset: v.Dataset, Manifest: v.Manifest, Restore: a.Restore,
		Recovery: r.CheckpointPrefix(a.Ordinal), Output: r.OutputPrefix(a.Ordinal), Cutoff: a.Cutoff, Timeout: a.Timeout}
	if v.Qualification() {
		x.Executable = t.TestDigest
		x.Fixture = t.FixtureDigest
	}
	return x
}

// CapacityFailure is evaluated independently on each side of the report
// protocol. A warning, a generic failure code or a mismatched host never pays
// for another launch.
func (m Report) CapacityFailure(v Plan) bool {
	if v.Qualification() || m.State != "failed" || !m.Drained || !m.WriterFenced || m.Contradictory || m.Started <= 0 ||
		m.Host == "" || m.LossHost != m.Host || m.LossAt < m.Started || m.LossAt > m.Stopped {
		return false
	}
	return v.Profile.Market == "spot" && m.Failure == "spot_reclaimed" || v.Profile.Market == "on-demand" && m.Failure == "host_lost"
}
