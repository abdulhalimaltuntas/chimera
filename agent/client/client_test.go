package client

import (
	"net/http"
	"testing"
	"time"
)

func TestNewClient(t *testing.T) {
	key := make([]byte, 32)
	c := New(Config{
		ServerURL:   "http://127.0.0.1:8443",
		AgentID:     "test-agent-001",
		Key:         key,
		BeaconSleep: 5 * time.Second,
	})

	if c.cfg.HTTPClient == nil {
		t.Fatal("expected default HTTP client")
	}
	if c.cfg.AgentID != "test-agent-001" {
		t.Fatalf("unexpected agent ID: %s", c.cfg.AgentID)
	}
}

func TestCustomHTTPClient(t *testing.T) {
	custom := &http.Client{Timeout: 10 * time.Second}
	key := make([]byte, 32)
	c := New(Config{
		ServerURL:  "http://127.0.0.1:8443",
		AgentID:    "test-agent-002",
		Key:        key,
		HTTPClient: custom,
	})

	if c.cfg.HTTPClient != custom {
		t.Fatal("expected custom HTTP client to be used")
	}
}

func TestGenerateCarrier(t *testing.T) {
	img := generateCarrier()
	bounds := img.Bounds()
	if bounds.Dx() != 512 || bounds.Dy() != 512 {
		t.Fatalf("unexpected carrier size: %dx%d", bounds.Dx(), bounds.Dy())
	}
}
