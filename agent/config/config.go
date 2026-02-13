package config

import (
	"encoding/hex"
	"fmt"
	"os"
	"time"
)

const (
	KeySize = 32
)

type Config struct {
	ServerURL string
	Key       []byte
	KeyPrev   []byte
	Interval  time.Duration
	CACert    string
	Cert      string
	KeyFile   string
}

func Load() (*Config, error) {
	keyHex := os.Getenv("CHIMERA_KEY")
	if keyHex == "" {
		return nil, fmt.Errorf("CHIMERA_KEY environment variable is required")
	}

	key, err := hex.DecodeString(keyHex)
	if err != nil {
		return nil, fmt.Errorf("CHIMERA_KEY must be valid hex: %w", err)
	}
	if len(key) != KeySize {
		return nil, fmt.Errorf("CHIMERA_KEY must be 64 hex chars (32 bytes), got %d bytes", len(key))
	}

	var keyPrev []byte
	if keyPrevHex := os.Getenv("CHIMERA_KEY_PREV"); keyPrevHex != "" {
		kp, err := hex.DecodeString(keyPrevHex)
		if err == nil && len(kp) == KeySize {
			keyPrev = kp
		}
	}

	serverURL := os.Getenv("CHIMERA_SERVER")
	if serverURL == "" {
		serverURL = "http://127.0.0.1:8443"
	}

	interval := 5 * time.Second
	if raw := os.Getenv("CHIMERA_INTERVAL"); raw != "" {
		parsed, err := time.ParseDuration(raw)
		if err != nil {
			return nil, fmt.Errorf("CHIMERA_INTERVAL invalid duration: %w", err)
		}
		interval = parsed
	}

	return &Config{
		ServerURL: serverURL,
		Key:       key,
		KeyPrev:   keyPrev,
		Interval:  interval,
		CACert:    os.Getenv("CHIMERA_CA_CERT"),
		Cert:      os.Getenv("CHIMERA_CLIENT_CERT"),
		KeyFile:   os.Getenv("CHIMERA_CLIENT_KEY"),
	}, nil
}
