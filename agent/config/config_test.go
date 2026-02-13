package config

import (
	"os"
	"testing"
	"time"
)

func TestLoadValid(t *testing.T) {
	os.Setenv("CHIMERA_KEY", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
	defer os.Unsetenv("CHIMERA_KEY")

	cfg, err := Load()
	if err != nil {
		t.Fatalf("Load failed: %v", err)
	}
	if len(cfg.Key) != KeySize {
		t.Fatalf("key length: got %d, want %d", len(cfg.Key), KeySize)
	}
	if cfg.ServerURL != "http://127.0.0.1:8443" {
		t.Fatalf("unexpected default server URL: %s", cfg.ServerURL)
	}
	if cfg.Interval != 5*time.Second {
		t.Fatalf("unexpected default interval: %s", cfg.Interval)
	}
}

func TestLoadMissingKey(t *testing.T) {
	os.Unsetenv("CHIMERA_KEY")
	_, err := Load()
	if err == nil {
		t.Fatal("expected error when CHIMERA_KEY is missing")
	}
}

func TestLoadInvalidHex(t *testing.T) {
	os.Setenv("CHIMERA_KEY", "not_valid_hex")
	defer os.Unsetenv("CHIMERA_KEY")
	_, err := Load()
	if err == nil {
		t.Fatal("expected error for invalid hex")
	}
}

func TestLoadShortKey(t *testing.T) {
	os.Setenv("CHIMERA_KEY", "aabbccdd")
	defer os.Unsetenv("CHIMERA_KEY")
	_, err := Load()
	if err == nil {
		t.Fatal("expected error for short key")
	}
}

func TestLoadCustomServer(t *testing.T) {
	os.Setenv("CHIMERA_KEY", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
	os.Setenv("CHIMERA_SERVER", "https://example.com:9999")
	defer os.Unsetenv("CHIMERA_KEY")
	defer os.Unsetenv("CHIMERA_SERVER")

	cfg, err := Load()
	if err != nil {
		t.Fatalf("Load failed: %v", err)
	}
	if cfg.ServerURL != "https://example.com:9999" {
		t.Fatalf("unexpected server URL: %s", cfg.ServerURL)
	}
}

func TestLoadCustomInterval(t *testing.T) {
	os.Setenv("CHIMERA_KEY", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
	os.Setenv("CHIMERA_INTERVAL", "10s")
	defer os.Unsetenv("CHIMERA_KEY")
	defer os.Unsetenv("CHIMERA_INTERVAL")

	cfg, err := Load()
	if err != nil {
		t.Fatalf("Load failed: %v", err)
	}
	if cfg.Interval != 10*time.Second {
		t.Fatalf("unexpected interval: %s", cfg.Interval)
	}
}

func TestLoadInvalidInterval(t *testing.T) {
	os.Setenv("CHIMERA_KEY", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
	os.Setenv("CHIMERA_INTERVAL", "invalid")
	defer os.Unsetenv("CHIMERA_KEY")
	defer os.Unsetenv("CHIMERA_INTERVAL")

	_, err := Load()
	if err == nil {
		t.Fatal("expected error for invalid interval")
	}
}
