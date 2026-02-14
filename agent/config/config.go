package config

import (
	"encoding/base64"
	"fmt"
	"log/slog"
	"os"
	"time"
)

type Config struct {
	ServerURL       string        `json:"server_url"`
	AgentID         string        `json:"agent_id"` // Optional: static AgentID
	BeaconInterval  time.Duration `json:"beacon_interval"`
	RequestTimeout  time.Duration `json:"request_timeout"`
	ShutdownTimeout time.Duration `json:"shutdown_timeout"`
	MaxBufferSize   int           `json:"max_buffer_size"`
	CACert          string        `json:"ca_cert"`
	Cert            string        `json:"cert"`
	KeyFile         string        `json:"key_file"`

	// Content fields for embedded certs
	CACertContent string
	CertContent   string
	KeyContent    string
}

// Global variables set via -ldflags
var (
	CompiledServerURL string
	CompiledAgentID   string
	CompiledCACert    string
	CompiledCert      string
	CompiledKey       string
)

func Load() (*Config, error) {
	serverURL := os.Getenv("CHIMERA_SERVER")
	if CompiledServerURL != "" {
		serverURL = CompiledServerURL // Ldflags take precedence for standalone payload
	}
	if serverURL == "" {
		serverURL = "https://127.0.0.1:8443" // Default to HTTPS
	}

	interval := 5 * time.Second
	if raw := os.Getenv("CHIMERA_INTERVAL"); raw != "" {
		parsed, err := time.ParseDuration(raw)
		if err != nil {
			return nil, fmt.Errorf("CHIMERA_INTERVAL invalid duration: %w", err)
		}
		interval = parsed
	}

	agentID := os.Getenv("CHIMERA_AGENT_ID")
	if CompiledAgentID != "" {
		agentID = CompiledAgentID
	}

	// Defaults for new fields
	reqTimeout := 30 * time.Second
	shutdownTimeout := 10 * time.Second
	maxBufferSize := 1024 * 1024 // 1MB

	if raw := os.Getenv("CHIMERA_TIMEOUT"); raw != "" {
		if parsed, err := time.ParseDuration(raw); err == nil {
			reqTimeout = parsed
		} else {
			slog.Warn("Invalid CHIMERA_TIMEOUT, using default", "error", err)
		}
	}

	cert := os.Getenv("CHIMERA_CLIENT_CERT")
	keyFile := os.Getenv("CHIMERA_CLIENT_KEY")
	caCert := os.Getenv("CHIMERA_CA_CERT")

	// If using compiled certs, we don't need env vars
	if CompiledCert != "" && CompiledKey != "" && CompiledCACert != "" {
		slog.Info("Using embedded certificates")
	} else if cert == "" || keyFile == "" {
		return nil, fmt.Errorf("mTLS required: CHIMERA_CLIENT_CERT and CHIMERA_CLIENT_KEY must be set (or compiled in)")
	}

	// Helper to decode B64 if present
	decode := func(s string) string {
		if s == "" {
			return ""
		}
		b, err := base64.StdEncoding.DecodeString(s)
		if err != nil {
			slog.Warn("Failed to decode compiled cert variable (assuming raw string)", "error", err)
			return s
		}
		return string(b)
	}

	return &Config{
		ServerURL:       serverURL,
		AgentID:         agentID,
		BeaconInterval:  interval,
		RequestTimeout:  reqTimeout,
		ShutdownTimeout: shutdownTimeout,
		MaxBufferSize:   maxBufferSize,
		CACert:          caCert,
		Cert:            cert,
		KeyFile:         keyFile,
		CACertContent:   decode(CompiledCACert),
		CertContent:     decode(CompiledCert),
		KeyContent:      decode(CompiledKey),
	}, nil
}
