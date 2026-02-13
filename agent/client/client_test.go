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

func TestCarrierCaching(t *testing.T) {
	key := make([]byte, 32)
	c := New(Config{
		ServerURL: "http://127.0.0.1:8443",
		AgentID:   "test-agent-cache",
		Key:       key,
	})

	if c.carrier == nil {
		t.Fatal("carrier should be pre-generated")
	}

	copy1 := c.getCarrier()
	copy2 := c.getCarrier()

	if &copy1.Pix[0] == &copy2.Pix[0] {
		t.Fatal("getCarrier should return a copy, not the original")
	}
}

func TestParseTaskEnvelopeV1(t *testing.T) {
	env := newEnvelope("task", map[string]any{
		"cmd_id":  float64(42),
		"command": "whoami",
	})
	data := env.toBytes()

	task, err := parseTaskEnvelope(data)
	if err != nil {
		t.Fatalf("parseTaskEnvelope: %v", err)
	}
	if task.CmdID != 42 {
		t.Fatalf("cmd_id: got %d, want 42", task.CmdID)
	}
	if task.Command != "whoami" {
		t.Fatalf("command: got %q, want %q", task.Command, "whoami")
	}
}

func TestParseTaskEnvelopeLegacy(t *testing.T) {
	legacy := []byte(`{"cmd_id":7,"command":"ls -la"}`)
	task, err := parseTaskEnvelope(legacy)
	if err != nil {
		t.Fatalf("parseTaskEnvelope legacy: %v", err)
	}
	if task.CmdID != 7 {
		t.Fatalf("cmd_id: got %d, want 7", task.CmdID)
	}
	if task.Command != "ls -la" {
		t.Fatalf("command: got %q, want %q", task.Command, "ls -la")
	}
}

func TestNewEnvelopeNonceUniqueness(t *testing.T) {
	e1 := newEnvelope("beacon", map[string]any{})
	e2 := newEnvelope("beacon", map[string]any{})
	if e1.Nonce == e2.Nonce {
		t.Fatal("nonces should be unique")
	}
}
