package client

import (
	"net/http"
	"testing"
	"time"
)

func TestNewClient(t *testing.T) {
	c := New(Config{
		ServerURL:      "http://127.0.0.1:8443",
		AgentID:        "test-agent-001",
		BeaconInterval: 5 * time.Second,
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
	c := New(Config{
		ServerURL:  "http://127.0.0.1:8443",
		AgentID:    "test-agent-002",
		HTTPClient: custom,
	})

	if c.cfg.HTTPClient != custom {
		t.Fatal("expected custom HTTP client to be used")
	}
}
