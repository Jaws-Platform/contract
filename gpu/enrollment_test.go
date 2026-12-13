package gpu

import (
	"crypto/ed25519"
	"testing"
)

func TestEnrollmentSeparatesAuthority(t *testing.T) {
	root, signer, _ := ed25519.GenerateKey(nil)
	newKey := func() []byte {
		key, _, err := ed25519.GenerateKey(nil)
		if err != nil {
			t.Fatal(err)
		}
		return key
	}
	actor := Principal{Human: true, Key: newKey(), Jobs: []string{"train"}}
	for _, tc := range []struct {
		name string
		edit func(*Policy)
		ok   bool
	}{
		{"explicit self approval", func(*Policy) {}, true},
		{"shared issuer", func(p *Policy) { p.ProofKey = p.SpendKey }, false},
		{"spend as human", func(p *Policy) { p.SpendKey = actor.Key }, false},
		{"root as issuer", func(p *Policy) { p.ProofKey = root }, false},
		{"root as human", func(p *Policy) { p.People["user"] = Principal{Human: true, Key: root} }, false},
		{"worker as human", func(p *Policy) { p.People["worker"] = Principal{Human: true, Worker: true, Key: newKey()} }, false},
		{"aliased submitter", func(p *Policy) { p.People["ci"] = Principal{Key: actor.Key} }, false},
		{"missing verifier", func(p *Policy) { p.ProofKey = nil }, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			p := Policy{SpendKey: newKey(), ProofKey: newKey(), People: map[string]Principal{"user": actor}, Approvers: Access{Users: []string{"user"}}}
			tc.edit(&p)
			e := Enrollment{Policy: p, Signature: ed25519.Sign(signer, Signed("enrollment", p))}
			if err := e.Verify(root); (err == nil) != tc.ok {
				t.Fatalf("verify returned %v", err)
			}
		})
	}
}

func TestQualificationScopeBindsEvidenceLocation(t *testing.T) {
	p := Policy{Binding: Binding{Project: "orchard", Repository: "origin", Region: "region", AccountID: "111111111111", Environment: "dev", Bucket: "bucket", Scratch: "scratch"}}
	for _, move := range []func(*Binding){
		func(b *Binding) { b.Repository = "different" },
		func(b *Binding) { b.AccountID = "222222222222" },
		func(b *Binding) { b.Region = "elsewhere" },
		func(b *Binding) { b.Environment = "production" },
		func(b *Binding) { b.Bucket = "other" },
		func(b *Binding) { b.Scratch = "reused" },
	} {
		q := p
		move(&q.Binding)
		if p.Scope() == q.Scope() {
			t.Errorf("accepted changed project placement %+v", q.Binding)
		}
	}
	q := p
	q.Binding.Commit = "another-experiment"
	q.Binding.Policy = "changed-prices"
	if p.Scope() != q.Scope() {
		t.Error("unrelated changes forced a paid qualification")
	}
}

func TestUnambiguousRecords(t *testing.T) {
	var o Object
	if Decode([]byte(`{"SHA256":"first","ſHA256":"second"}`), &o) == nil {
		t.Fatal("accepted duplicate Unicode field alias")
	}
	for _, raw := range []string{"128.00000000000001", "0.50000000000000001", "1e-400", "9007199254740993", "null", `"1"`} {
		if _, ok := exactNumber([]byte(raw)); ok {
			t.Errorf("accepted %s", raw)
		}
	}
	for _, raw := range []string{"128.00", "0.50", "5e-1", "-0.005", "120000", "-0", "1E+6", "0.000000001"} {
		if _, ok := exactNumber([]byte(raw)); !ok {
			t.Errorf("denied %s", raw)
		}
	}
}
