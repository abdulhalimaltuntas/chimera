package transport

import (
	"bytes"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"os"
	"sync"
	"time"
)

type Config struct {
	ServerURL      string
	AgentID        string
	RequestTimeout time.Duration

	
	CACert        string
	Cert          string
	KeyFile       string
	CACertContent string
	CertContent   string
	KeyContent    string

	HTTPClient *http.Client
}


type CircuitBreaker struct {
	mu           sync.Mutex
	failures     int
	threshold    int
	lastFailure  time.Time
	resetTimeout time.Duration
	state        State
}

type State int

const (
	StateClosed State = iota
	StateOpen
	StateHalfOpen
)

func NewCircuitBreaker(threshold int, resetTimeout time.Duration) *CircuitBreaker {
	return &CircuitBreaker{
		threshold:    threshold,
		resetTimeout: resetTimeout,
		state:        StateClosed,
	}
}

func (cb *CircuitBreaker) CanRequest() bool {
	cb.mu.Lock()
	defer cb.mu.Unlock()

	if cb.state == StateOpen {
		if time.Since(cb.lastFailure) > cb.resetTimeout {
			cb.state = StateHalfOpen
			return true
		}
		return false
	}
	return true
}

func (cb *CircuitBreaker) RecordSuccess() {
	cb.mu.Lock()
	defer cb.mu.Unlock()

	if cb.state != StateClosed {
		slog.Info("Circuit breaker recovered")
	}
	cb.failures = 0
	cb.state = StateClosed
}

func (cb *CircuitBreaker) RecordFailure() {
	cb.mu.Lock()
	defer cb.mu.Unlock()

	cb.failures++
	cb.lastFailure = time.Now()

	if cb.state == StateHalfOpen {
		cb.state = StateOpen
		slog.Warn("Circuit breaker re-tripped (half-open failure)")
		return
	}

	if cb.failures >= cb.threshold {
		if cb.state != StateOpen {
			cb.state = StateOpen
			slog.Warn("Circuit breaker tripped", "failures", cb.failures)
		}
	}
}


type Client struct {
	cfg Config
	cb  *CircuitBreaker
}

func New(cfg Config) *Client {
	if cfg.HTTPClient == nil {
		transport := &http.Transport{
			Proxy:                 http.ProxyFromEnvironment,
			ForceAttemptHTTP2:     true,
			MaxIdleConns:          100,
			IdleConnTimeout:       90 * time.Second,
			TLSHandshakeTimeout:   10 * time.Second,
			ExpectContinueTimeout: 1 * time.Second,
		}

		
		var caCertBytes []byte
		var err error

		if cfg.CACertContent != "" {
			caCertBytes = []byte(cfg.CACertContent)
		} else if cfg.CACert != "" {
			caCertBytes, err = os.ReadFile(cfg.CACert)
			if err != nil {
				slog.Warn("Failed to read CA cert", "path", cfg.CACert, "error", err)
			}
		}

		if len(caCertBytes) > 0 {
			caCertPool := x509.NewCertPool()
			if ok := caCertPool.AppendCertsFromPEM(caCertBytes); !ok {
				slog.Warn("Failed to append CA certs")
			}

			tlsConfig := &tls.Config{
				RootCAs: caCertPool,
			}

			var cert tls.Certificate
			certLoaded := false

			if cfg.CertContent != "" && cfg.KeyContent != "" {
				cert, err = tls.X509KeyPair([]byte(cfg.CertContent), []byte(cfg.KeyContent))
				if err != nil {
					slog.Error("Failed to parse embedded client keypair", "error", err)
				} else {
					certLoaded = true
				}
			} else if cfg.Cert != "" && cfg.KeyFile != "" {
				cert, err = tls.LoadX509KeyPair(cfg.Cert, cfg.KeyFile)
				if err != nil {
					slog.Error("Failed to load client keypair", "cert", cfg.Cert, "key", cfg.KeyFile, "error", err)
				} else {
					certLoaded = true
				}
			}

			if certLoaded {
				tlsConfig.Certificates = []tls.Certificate{cert}
				slog.Info("mTLS enabled")
			}
			transport.TLSClientConfig = tlsConfig
		}

		timeout := cfg.RequestTimeout
		if timeout == 0 {
			timeout = 30 * time.Second
		}

		cfg.HTTPClient = &http.Client{
			Timeout:   timeout,
			Transport: transport,
		}
	}

	return &Client{
		cfg: cfg,
		cb:  NewCircuitBreaker(5, 30*time.Second),
	}
}


func (c *Client) Post(endpoint string, payload any) ([]byte, error) {
	if !c.cb.CanRequest() {
		return nil, fmt.Errorf("circuit breaker open")
	}

	data, err := json.Marshal(payload)
	if err != nil {
		return nil, fmt.Errorf("marshal: %w", err)
	}

	req, err := http.NewRequest("POST", c.cfg.ServerURL+endpoint, bytes.NewBuffer(data))
	if err != nil {
		return nil, fmt.Errorf("new request: %w", err)
	}
	req.Header.Set("Content-Type", "application/json")
	if c.cfg.AgentID != "" {
		req.Header.Set("X-Agent-ID", c.cfg.AgentID)
	}

	return c.execute(req)
}


func (c *Client) Get(endpoint string) ([]byte, error) {
	if !c.cb.CanRequest() {
		return nil, fmt.Errorf("circuit breaker open")
	}

	req, err := http.NewRequest("GET", c.cfg.ServerURL+endpoint, nil)
	if err != nil {
		return nil, fmt.Errorf("new request: %w", err)
	}
	if c.cfg.AgentID != "" {
		req.Header.Set("X-Agent-ID", c.cfg.AgentID)
	}

	return c.execute(req)
}

func (c *Client) execute(req *http.Request) ([]byte, error) {
	resp, err := c.cfg.HTTPClient.Do(req)
	if err != nil {
		c.cb.RecordFailure()
		return nil, fmt.Errorf("do request: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode == http.StatusNoContent {
		c.cb.RecordSuccess()
		return nil, nil
	}

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		c.cb.RecordFailure()
		return nil, fmt.Errorf("read body: %w", err)
	}

	if resp.StatusCode != http.StatusOK {
		if resp.StatusCode >= 500 || resp.StatusCode == 429 {
			c.cb.RecordFailure()
		} else {
			c.cb.RecordSuccess()
		}
		return nil, fmt.Errorf("server error %d: %s", resp.StatusCode, string(body))
	}

	c.cb.RecordSuccess()
	return body, nil
}
