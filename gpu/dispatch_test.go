package gpu

import (
	"crypto/ed25519"
	"testing"

	"github.com/Jaws-Platform/contract/gpu/local"
)

func TestIndependentDispatchFence(t *testing.T) {
	key, private, err := ed25519.GenerateKey(nil)
	if err != nil {
		t.Fatal(err)
	}
	store := local.Directory(t.TempDir())
	b := Binding{Project: "orchard", Region: "example", Bucket: "artifacts"}
	d := DispatchDecision{Project: b.Project, Target: b.DispatchTarget(), Operator: "operator", At: 10, Enable: true}
	if DispatchAllowed(store, key, b, 10) || RecordDispatch(store, key, b, d, 10) == nil {
		t.Fatal("default activation")
	}
	d.Signature = ed25519.Sign(private, Signed("approval", d))
	if RecordDispatch(store, key, b, d, 10) == nil {
		t.Fatal("job approval enabled a project")
	}
	d.Signature = nil
	d.Signature = ed25519.Sign(private, Signed("dispatch", d))
	if RecordDispatch(store, key, b, d, 9) == nil || RecordDispatch(store, key, b, d, 10) != nil || !DispatchAllowed(store, key, b, 10) {
		t.Fatal("bad activation window")
	}
	other := b
	other.Bucket = "different"
	if DispatchAllowed(store, key, other, 11) {
		t.Fatal("wrong installation target")
	}
	stop := d
	stop.Enable = false
	stop.Signature = nil
	stop.Signature = ed25519.Sign(private, Signed("dispatch", stop))
	for range 2 {
		if RecordDispatch(store, key, b, stop, 11) != nil || RecordDispatch(store, key, b, d, 11) == nil || DispatchAllowed(store, key, b, 11) {
			t.Fatal("closure bypassed")
		}
	}
}
