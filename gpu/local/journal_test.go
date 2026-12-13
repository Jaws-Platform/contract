package local

import (
	"sync"
	"sync/atomic"
	"testing"
)

func TestExclusiveCreation(t *testing.T) {
	dir := Directory(t.TempDir())
	var won atomic.Int32
	var wg sync.WaitGroup
	for range 20 {
		wg.Go(func() {
			if dir.Create("grant/1", []byte("bound")) == nil {
				won.Add(1)
			}
		})
	}
	wg.Wait()
	if b, err := dir.Read("grant/1"); err != nil || string(b) != "bound" || won.Load() != 1 {
		t.Fatalf("record %s, %v winners %d", b, err, won.Load())
	}
}

func TestIndependentArchiveCount(t *testing.T) {
	dir := Directory(t.TempDir())
	for _, key := range []string{"send/1", "cancel/2", "archive/a/1", "archive/b/1", "archive/a/2"} {
		if err := dir.Create(key, []byte(key)); err != nil {
			t.Fatal(err)
		}
	}
	if count, err := dir.ArchiveCount(); count != 3 || err != nil {
		t.Fatalf("entries %d, error %v", count, err)
	}
}
