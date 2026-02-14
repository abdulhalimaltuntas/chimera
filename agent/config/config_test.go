package config

import (
	"os"
	"testing"
	"time"
)

func TestLoadValid(t *testing.T) {
	os.Setenv("CHIMERA_CLIENT_CERT", "/tmp/client.crt")
	os.Setenv("CHIMERA_CLIENT_KEY", "/tmp/client.key")
	defer os.Unsetenv("CHIMERA_CLIENT_CERT")
	defer os.Unsetenv("CHIMERA_CLIENT_KEY")

	cfg, err := Load()
	if err != nil {
		t.Fatalf("Load failed: %v", err)
	}
	if cfg.Cert != "/tmp/client.crt" {
		t.Fatalf("unexpected cert: %s", cfg.Cert)
	}
	if cfg.ServerURL != "https://127.0.0.1:8443" {
		t.Fatalf("unexpected default server URL: %s", cfg.ServerURL)
	}
	if cfg.BeaconInterval != 5*time.Second {
		t.Fatalf("unexpected default interval: %s", cfg.BeaconInterval)
	}
}

func TestLoadMissingCert(t *testing.T) {
	os.Unsetenv("CHIMERA_CLIENT_CERT")
	os.Unsetenv("CHIMERA_CLIENT_KEY")
	_, err := Load()
	if err == nil {
		t.Fatal("expected error when mTLS certs are missing")
	}
}

func TestLoadCustomServer(t *testing.T) {
	os.Setenv("CHIMERA_CLIENT_CERT", "/tmp/client.crt")
	os.Setenv("CHIMERA_CLIENT_KEY", "/tmp/client.key")
	os.Setenv("CHIMERA_SERVER", "https://example.com:9999")
	defer os.Unsetenv("CHIMERA_CLIENT_CERT")
	defer os.Unsetenv("CHIMERA_CLIENT_KEY")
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
	os.Setenv("CHIMERA_CLIENT_CERT", "/tmp/client.crt")
	os.Setenv("CHIMERA_CLIENT_KEY", "/tmp/client.key")
	os.Setenv("CHIMERA_INTERVAL", "10s")
	defer os.Unsetenv("CHIMERA_CLIENT_CERT")
	defer os.Unsetenv("CHIMERA_CLIENT_KEY")
	defer os.Unsetenv("CHIMERA_INTERVAL")

	cfg, err := Load()
	if err != nil {
		t.Fatalf("Load failed: %v", err)
	}
	if cfg.BeaconInterval != 10*time.Second {
		t.Fatalf("unexpected interval: %s", cfg.BeaconInterval)
	}
}

func TestLoadInvalidInterval(t *testing.T) {
	os.Setenv("CHIMERA_CLIENT_CERT", "/tmp/client.crt")
	os.Setenv("CHIMERA_CLIENT_KEY", "/tmp/client.key")
	os.Setenv("CHIMERA_INTERVAL", "invalid")
	defer os.Unsetenv("CHIMERA_CLIENT_CERT")
	defer os.Unsetenv("CHIMERA_CLIENT_KEY")
	defer os.Unsetenv("CHIMERA_INTERVAL")

	_, err := Load()
	if err == nil {
		t.Fatal("expected error for invalid interval")
	}
}
