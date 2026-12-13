// Package local supplies a durable single-host journal for offline installations.
// It contains no issuance authority or network transport.
package local

import (
	"crypto/sha256"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

// Directory is an existing private directory on a filesystem with atomic
// hard links. The key never becomes a user-controlled filesystem path.
type Directory string

func (d Directory) path(key string) string {
	name := fmt.Sprintf("%x", sha256.Sum256([]byte(key)))
	if strings.HasPrefix(key, "archive/") {
		name = "archive-" + name
	}
	return filepath.Join(string(d), name)
}

func (d Directory) ArchiveCount() (int64, error) {
	entries, err := os.ReadDir(string(d))
	if err != nil {
		return 0, err
	}
	var n int64
	for _, entry := range entries {
		if strings.HasPrefix(entry.Name(), "archive-") {
			n++
		}
	}
	return n, nil
}
func (d Directory) Read(key string) ([]byte, error) { return os.ReadFile(d.path(key)) }
func (d Directory) Create(key string, value []byte) error {
	f, err := os.CreateTemp(string(d), ".pending-")
	if err != nil {
		return err
	}
	defer os.Remove(f.Name())
	if _, err = f.Write(value); err == nil {
		err = f.Sync()
	}
	if closeErr := f.Close(); err == nil {
		err = closeErr
	}
	if err != nil {
		return err
	}
	if err = os.Link(f.Name(), d.path(key)); err != nil {
		return err
	}
	dir, err := os.Open(string(d))
	if err != nil {
		return err
	}
	defer dir.Close()
	return dir.Sync()
}
