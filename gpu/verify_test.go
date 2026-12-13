package gpu

import (
	"crypto/ed25519"
	"testing"
)

func TestStrictRecords(t *testing.T) {
	for _, raw := range []string{`{"Role":"a","Role":"b"}`, `{"role":"a","Role":"b"}`, `{"Version":"1","target":"other"}`, `{"Version":"1"}null`, `{"nested":{"a":1,"a":2}}`} {
		var v Object
		if Decode([]byte(raw), &v) == nil {
			t.Fatalf("accepted %s", raw)
		}
	}
	var schema Schema
	if Decode([]byte(`{"type":"object","$ref":"https://invalid.example/schema"}`), &schema) == nil {
		t.Fatal("accepted an external reference")
	}
}

func TestSeparateSignaturesAndExclusiveWindow(t *testing.T) {
	actor, key, _ := ed25519.GenerateKey(nil)
	spend, issuer, _ := ed25519.GenerateKey(nil)
	p := Policy{
		Binding:   Binding{Project: "lab", Window: 60},
		Approvers: Access{Groups: []string{"trainers"}},
		People:    map[string]Principal{"user": {Human: true, Key: actor, Groups: []string{"trainers"}}},
		SpendKey:  spend,
	}
	s := Submission{Request: "x", Plan: Plan{Choice: Selection{Job: "fit"}, Price: Price{Allowance: 20}, Exposure: 10}}
	d := Decision{Project: "lab", ID: "approval", Job: "fit", Request: "x", Plan: Hash(s.Plan), Actor: "user", Approved: true, At: 10, Before: 70}
	d.Signature = ed25519.Sign(key, Signed("approval", d))
	g := Grant{Decision: d, Until: 200, Amount: 10}
	g.Signature = ed25519.Sign(issuer, Signed("spend", g))
	for _, tc := range []struct {
		accepted, now int64
		ok            bool
	}{{9, 11, false}, {69, 69, true}, {70, 70, false}, {71, 71, false}, {69, 180, true}, {69, 200, false}} {
		if err := p.VerifyGrant(s, g, tc.accepted, tc.now); (err == nil) != tc.ok {
			t.Errorf("accepted=%d now=%d: %v", tc.accepted, tc.now, err)
		}
	}
	bad := g
	bad.Signature = d.Signature
	if p.VerifyGrant(s, bad, 60, 60) == nil {
		t.Fatal("approval reused as spend grant")
	}
	s.Plan.Choice.Retries = new(int64)
	if p.VerifyGrant(s, g, 60, 60) == nil {
		t.Fatal("substituted zero for omission")
	}
}

func TestInventoryRequiresExactScopeAndRoles(t *testing.T) {
	item := Object{Key: "outputs/run/weights", Role: "model", Version: "v-1", Bytes: 7, SHA256: Sum([]byte("weights"))}
	roles := map[string]int{"model": 1}
	if err := Inventory([]Object{item}, roles, "outputs/run/"); err != nil {
		t.Fatal(err)
	}
	for _, key := range []string{"outputs/run2/weights", "outputs/run/../other", "outputs/run//weights", "outputs/run/a\\b"} {
		item.Key = key
		if Inventory([]Object{item}, roles, "outputs/run/") == nil {
			t.Errorf("accepted %q", key)
		}
	}
}

func TestCapacityEvidenceIsConjunctive(t *testing.T) {
	for _, pair := range []struct{ market, reason string }{{"spot", "spot_reclaimed"}, {"on-demand", "host_lost"}} {
		p := Plan{Profile: Profile{Market: pair.market}}
		m := Report{State: "failed", Host: "a", LossHost: "a", Started: 10, LossAt: 15, Stopped: 20, Failure: pair.reason, WriterFenced: true, Drained: true}
		if !m.CapacityFailure(p) {
			t.Fatal("eligible failure denied")
		}
		for _, alter := range []func(*Report){
			func(x *Report) { x.Contradictory = true }, func(x *Report) { x.WriterFenced = false }, func(x *Report) { x.LossHost = "b" },
			func(x *Report) { x.LossAt = 9 }, func(x *Report) { x.LossAt = 21 }, func(x *Report) { x.Drained = false },
			func(x *Report) { x.State = "running" }, func(x *Report) { x.Failure = "warning" },
		} {
			x := m
			alter(&x)
			if x.CapacityFailure(p) {
				t.Fatalf("accepted %+v", x)
			}
		}
		p.Kind = "restore-qualification"
		if m.CapacityFailure(p) {
			t.Fatal("qualification accepted for replacement")
		}
	}
}
