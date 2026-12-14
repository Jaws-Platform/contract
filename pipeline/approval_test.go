package pipeline

import (
	"bytes"
	"crypto/ed25519"
	"encoding/base64"
	"encoding/json"
	"strings"
	"testing"
)

func testKey(seed byte) ed25519.PrivateKey {
	return ed25519.NewKeyFromSeed(bytes.Repeat([]byte{seed}, ed25519.SeedSize))
}

func testApproval() Approval {
	digest := func(c string) string { return "sha256:" + strings.Repeat(c, 64) }
	return Approval{
		Schema: ApprovalSchema, Project: "catalog-api", Deployment: "release",
		Release: "4f0c0000-0000-4000-8000-000000000001", Stage: "prod",
		Attempt: "b92c10c6-0000-4000-8000-000000000001", Approver: "platform-owner",
		Image: digest("a"), Pipeline: digest("b"), Enrollment: digest("c"),
		ReplacesImage: digest("d"), ReplacesRevision: "rev-30d4f296a7d442b8a61430c876690a5a",
		ApprovedAt: 1797200000, ExpiresAt: 1797286400,
	}
}

func TestSignAndVerify(t *testing.T) {
	key := testKey(1)
	public := key.Public().(ed25519.PublicKey)
	envelope, err := Sign(testApproval(), key)
	if err != nil {
		t.Fatal(err)
	}
	if got, err := Verify(envelope, public); err != nil || got != testApproval() {
		t.Fatalf("got %+v, %v", got, err)
	}

	signed := func(payload []byte, prefix string) Envelope {
		return Envelope{
			base64.StdEncoding.EncodeToString(payload),
			base64.StdEncoding.EncodeToString(ed25519.Sign(key, append([]byte(prefix), payload...))),
		}
	}
	payload, _ := base64.StdEncoding.DecodeString(envelope.Payload)
	if _, err := Verify(signed(payload, "jaws.approval/1\n"), public); err != nil {
		t.Fatalf("the signed message is not the documented one: %v", err)
	}
	if _, err := Verify(envelope, testKey(2).Public().(ed25519.PublicKey)); err == nil {
		t.Error("another key verified")
	}
	if _, err := Verify(envelope, nil); err == nil {
		t.Error("an absent key verified")
	}
	for i := range payload {
		changed := bytes.Clone(payload)
		changed[i] ^= 1
		if _, err := Verify(Envelope{base64.StdEncoding.EncodeToString(changed), envelope.Signature}, public); err == nil {
			t.Fatalf("accepted a payload changed at byte %d", i)
		}
	}
	extra := append(bytes.TrimSuffix(payload, []byte("}")), []byte(`,"note":"x"}`)...)
	for name, bad := range map[string]Envelope{
		"signature without the prefix": signed(payload, ""),
		"unknown member":               signed(extra, "jaws.approval/1\n"),
		"trailing data":                signed(append(bytes.Clone(payload), "{}"...), "jaws.approval/1\n"),
		"not base64":                   {"!", envelope.Signature},
		"short signature":              {envelope.Payload, "AAEC"},
		"empty":                        {},
	} {
		_, err := Verify(bad, public)
		if err == nil {
			t.Errorf("%s: accepted", name)
		} else if strings.Contains(err.Error(), "catalog-api") {
			t.Errorf("%s: the error repeats the payload: %v", name, err)
		}
	}
}

func TestApprovalCheck(t *testing.T) {
	if err := testApproval().Check(); err != nil {
		t.Fatal(err)
	}
	upper := "B92C10C6-0000-4000-8000-000000000001"
	for name, change := range map[string]func(*Approval){
		"schema":              func(a *Approval) { a.Schema = "jaws.approval/2" },
		"no project":          func(a *Approval) { a.Project = "" },
		"no deployment":       func(a *Approval) { a.Deployment = "" },
		"no stage":            func(a *Approval) { a.Stage = "" },
		"no approver":         func(a *Approval) { a.Approver = "" },
		"no revision":         func(a *Approval) { a.ReplacesRevision = "" },
		"release":             func(a *Approval) { a.Release = "release-1" },
		"attempt":             func(a *Approval) { a.Attempt = upper },
		"image":               func(a *Approval) { a.Image = "latest" },
		"image in capitals":   func(a *Approval) { a.Image = "sha256:" + strings.Repeat("A", 64) },
		"pipeline":            func(a *Approval) { a.Pipeline = "" },
		"enrollment":          func(a *Approval) { a.Enrollment = "sha256:" + strings.Repeat("c", 63) },
		"replaces image":      func(a *Approval) { a.ReplacesImage = "" },
		"no time":             func(a *Approval) { a.ApprovedAt = 0 },
		"expires immediately": func(a *Approval) { a.ExpiresAt = a.ApprovedAt },
	} {
		t.Run(name, func(t *testing.T) {
			a := testApproval()
			change(&a)
			if a.Check() == nil {
				t.Error("Check accepted it")
			}
			if _, err := Sign(a, testKey(1)); err == nil {
				t.Error("Sign accepted it")
			}
			payload, _ := json.Marshal(a)
			message := append([]byte("jaws.approval/1\n"), payload...)
			envelope := Envelope{
				base64.StdEncoding.EncodeToString(payload),
				base64.StdEncoding.EncodeToString(ed25519.Sign(testKey(1), message)),
			}
			if _, err := Verify(envelope, testKey(1).Public().(ed25519.PublicKey)); err == nil {
				t.Error("Verify accepted it")
			}
		})
	}
}

func TestPublicKeyText(t *testing.T) {
	const text = "ed25519:AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8="
	key, err := ParsePublicKey(text)
	if err != nil || FormatPublicKey(key) != text {
		t.Fatal(key, err)
	}
	for _, bad := range []string{"", "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=", "ed25519:", "ed25519:AAEC", text + "\n", "rsa:AAEC"} {
		if _, err := ParsePublicKey(bad); err == nil {
			t.Errorf("%q accepted", bad)
		}
	}
}

func TestRestoreAttempts(t *testing.T) {
	const a = "b92c10c6-0000-4000-8000-000000000001"
	if got := RestoreAttempt(a, 2); got != a+"-restore-2" {
		t.Fatal(got)
	}
	for candidate, want := range map[string]bool{
		a + "-restore-1": true, a + "-restore-12": true, a: false,
		a + "-restore-0": false, a + "-restore-01": false, a + "-restore-1x": false, "x-restore-1": false,
	} {
		if RestoreOf(candidate, a) != want {
			t.Error(candidate)
		}
	}
}
