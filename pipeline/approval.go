package pipeline

import (
	"crypto/ed25519"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"regexp"
	"slices"
	"strings"
)

// ApprovalSchema names the form of an approval. It also begins the signed
// message, so a signature made for anything else cannot pass as an approval.
const ApprovalSchema = "jaws.approval/1"

// Approval is what a named person signs for one stage of one release.
type Approval struct {
	Schema           string `json:"schema"`
	Project          string `json:"project"`
	Deployment       string `json:"deployment"`
	Release          string `json:"release"` // UUID
	Stage            string `json:"stage"`
	Attempt          string `json:"attempt"` // UUID, created before the approval
	Approver         string `json:"approver"`
	Image            string `json:"image"`      // digest
	Pipeline         string `json:"pipeline"`   // digest of the resolved pipeline
	Enrollment       string `json:"enrollment"` // digest of the Worker's configuration
	ReplacesImage    string `json:"replaces_image"`
	ReplacesRevision string `json:"replaces_revision"`
	ApprovedAt       int64  `json:"approved_at"` // Unix seconds
	ExpiresAt        int64  `json:"expires_at"`
}

// Envelope carries an approval exactly as signed. Both fields are standard
// base64.
type Envelope struct {
	Payload   string `json:"payload"`
	Signature string `json:"signature"`
}

var (
	digestForm  = regexp.MustCompile(`^sha256:[0-9a-f]{64}$`)
	uuidForm    = regexp.MustCompile(`^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$`)
	restoreForm = regexp.MustCompile(`^-restore-[1-9][0-9]*$`)
)

// Check reports a malformed approval. It does not look at the clock.
func (a Approval) Check() error {
	if a.Schema != ApprovalSchema {
		return errors.New("approval: unsupported schema")
	}
	for _, f := range []struct {
		name, value string
		form        *regexp.Regexp
	}{
		{"project", a.Project, nameForm}, {"deployment", a.Deployment, nameForm},
		{"release", a.Release, uuidForm}, {"stage", a.Stage, nameForm},
		{"attempt", a.Attempt, uuidForm}, {"approver", a.Approver, nameForm},
		{"image", a.Image, digestForm}, {"pipeline", a.Pipeline, digestForm},
		{"enrollment", a.Enrollment, digestForm},
		{"replaces_image", a.ReplacesImage, digestForm}, {"replaces_revision", a.ReplacesRevision, nameForm},
	} {
		if !f.form.MatchString(f.value) {
			return fmt.Errorf("approval: invalid %s", f.name)
		}
	}
	if a.ApprovedAt <= 0 || a.ExpiresAt <= a.ApprovedAt {
		return errors.New("approval: invalid times")
	}
	return nil
}

func signedMessage(payload []byte) []byte {
	return append([]byte(ApprovalSchema+"\n"), payload...)
}

// Sign checks and signs an approval.
func Sign(a Approval, key ed25519.PrivateKey) (Envelope, error) {
	if err := a.Check(); err != nil {
		return Envelope{}, err
	}
	if len(key) != ed25519.PrivateKeySize {
		return Envelope{}, errors.New("approval: invalid signing key")
	}
	payload, err := json.Marshal(a)
	if err != nil {
		return Envelope{}, err
	}
	return Envelope{
		Payload:   base64.StdEncoding.EncodeToString(payload),
		Signature: base64.StdEncoding.EncodeToString(ed25519.Sign(key, signedMessage(payload))),
	}, nil
}

// Verify returns the approval in an envelope that key signed. The caller still
// compares it with the release, the host and the clock.
func Verify(e Envelope, key ed25519.PublicKey) (Approval, error) {
	if len(key) != ed25519.PublicKeySize || weak(key) {
		return Approval{}, errors.New("approval: invalid public key")
	}
	payload, err := decodeBase64(e.Payload)
	if err != nil {
		return Approval{}, errors.New("approval: the payload is not base64")
	}
	signature, err := decodeBase64(e.Signature)
	if err != nil || !ed25519.Verify(key, signedMessage(payload), signature) {
		return Approval{}, errors.New("approval: invalid signature")
	}
	var a Approval
	if decode(payload, &a) != nil {
		return Approval{}, errors.New("approval: malformed payload")
	}
	if err := a.Check(); err != nil {
		return Approval{}, err
	}
	return a, nil
}

// decodeBase64 refuses the line breaks that the standard decoder skips.
func decodeBase64(text string) ([]byte, error) {
	if strings.ContainsAny(text, "\r\n") {
		return nil, errors.New("line break in base64")
	}
	return base64.StdEncoding.Strict().DecodeString(text)
}

const keyPrefix = "ed25519:"

// ParsePublicKey reads "ed25519:" followed by the key in standard base64.
func ParsePublicKey(text string) (ed25519.PublicKey, error) {
	encoded, ok := strings.CutPrefix(text, keyPrefix)
	key, err := base64.StdEncoding.Strict().DecodeString(encoded)
	if !ok || err != nil || len(key) != ed25519.PublicKeySize || FormatPublicKey(key) != text {
		return nil, errors.New(`expected "ed25519:" and a public key of 32 bytes in base64`)
	}
	if weak(key) {
		return nil, errors.New("this public key is weak: anyone can forge its signatures")
	}
	return key, nil
}

// weakKeys are the encodings of the points of small order, without the sign
// bit. A signature for one can be made without a private key, and crypto/ed25519
// accepts it. All zeros is also what a forgotten placeholder decodes to.
var weakKeys = []string{
	"0000000000000000000000000000000000000000000000000000000000000000",
	"0100000000000000000000000000000000000000000000000000000000000000",
	"26e8958fc2b227b045c3f489f2ef98f0d5dfac05d3c63339b13802886d53fc05",
	"c7176a703d4dd84fba3c0b760d10670f2a2053fa2c39ccc64ec7fd7792ac037a",
	"ecffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f",
	"edffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f",
	"eeffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f",
}

// weak expects a key of the right size.
func weak(key ed25519.PublicKey) bool {
	unsigned := slices.Clone(key)
	unsigned[len(unsigned)-1] &^= 0x80
	return slices.Contains(weakKeys, hex.EncodeToString(unsigned))
}

// FormatPublicKey writes the form ParsePublicKey reads.
func FormatPublicKey(key ed25519.PublicKey) string {
	return keyPrefix + base64.StdEncoding.EncodeToString(key)
}

// RestoreAttempt names the nth restore, from 1, of a deploy attempt.
func RestoreAttempt(attempt string, n int) string {
	return fmt.Sprintf("%s-restore-%d", attempt, n)
}

// RestoreOf reports whether candidate is a restore of attempt.
func RestoreOf(candidate, attempt string) bool {
	rest, ok := strings.CutPrefix(candidate, attempt)
	return ok && attempt != "" && restoreForm.MatchString(rest)
}
