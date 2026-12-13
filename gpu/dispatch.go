package gpu

import (
	"errors"
	"io/fs"
)

// DispatchDecision is installation evidence. A project job approval cannot
// activate an installation. A separate journal per installation keeps this
// decision independent of the operational database and controller lifetime.
type DispatchDecision struct {
	Project, Target, Operator string
	At                        int64
	Enable                    bool
	Signature                 []byte
}

// DispatchTarget identifies the protected project placement. Per-job input
// revisions, prices and retry ceilings remain bound to individual approvals.
func (b Binding) DispatchTarget() string {
	return Hash([]string{b.Project, b.Repository, b.AccountID, b.Region, b.Environment, b.Bucket, b.Train, b.Qualify})
}

func (d DispatchDecision) verified(root []byte, b Binding, now int64) bool {
	sig := d.Signature
	d.Signature = nil
	return Label.MatchString(d.Project) && d.Project == b.Project && d.Target == b.DispatchTarget() &&
		Label.MatchString(d.Operator) && d.At > 0 && d.At <= now && valid(root, "dispatch", d, sig)
}

func closed(j Journal, project string) bool {
	_, err := j.Read("dispatch/closed/" + project)
	return !errors.Is(err, fs.ErrNotExist)
}

// RecordDispatch is for the installation authority only. Closing a project
// is monotonic. No replay of a previous enable can undo a cutoff. Reactivation
// needs independent reconciliation and is outside this protocol.
func RecordDispatch(j Journal, root []byte, b Binding, d DispatchDecision, now int64) error {
	if j == nil || !d.verified(root, b, now) {
		return errors.New("invalid dispatch decision")
	}
	if !d.Enable {
		return Preserve(j, "dispatch/closed/"+b.Project, Bytes(d))
	}
	if closed(j, b.Project) {
		return errors.New("dispatch closed")
	}
	if err := Preserve(j, "dispatch/enabled/"+b.Project, Bytes(d)); err != nil {
		return err
	}
	if !DispatchAllowed(j, root, b, now) {
		return errors.New("dispatch verification failed")
	}
	return nil
}

// DispatchAllowed is checked at the point of use. Missing authorization,
// unreadable records, different placements and malformed signatures deny.
func DispatchAllowed(j Journal, root []byte, b Binding, now int64) bool {
	if j == nil || !Label.MatchString(b.Project) {
		return false
	}
	raw, err := j.Read("dispatch/enabled/" + b.Project)
	var d DispatchDecision
	return err == nil && Decode(raw, &d) == nil && d.Enable && d.verified(root, b, now) && !closed(j, b.Project)
}
