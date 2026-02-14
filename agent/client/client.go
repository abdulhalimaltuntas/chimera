package client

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
	ServerURL string
	AgentID   string

	BeaconInterval time.Duration
	RequestTimeout time.Duration
	HTTPClient     *http.Client
	CACert         string
	Cert           string
	KeyFile        string

	CACertContent string
	CertContent   string
	KeyContent    string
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

		// Load CA Cert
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
	// Default CB: 5 failures, 30s timeout
	return &Client{
		cfg: cfg,
		cb:  NewCircuitBreaker(5, 30*time.Second),
	}
}

func (c *Client) sendRequest(endpoint string, msgType string, payload map[string]any) ([]byte, error) {
	if !c.cb.CanRequest() {
		return nil, fmt.Errorf("circuit breaker open")
	}

	// Add metadata to payload if needed, or just send payload
	// The current protocol expects an envelope? The server code previously handled envelopes.
	// We'll stick to a simple JSON payload.

	// Add message type to payload for server routing if needed,
	// but the server routes seem to be specific enough (/beacon, /task/X, etc).
	// The Python server might expect specific fields.

	data, err := json.Marshal(payload)
	if err != nil {
		return nil, fmt.Errorf("marshal: %w", err)
	}

	req, err := http.NewRequest("POST", c.cfg.ServerURL+endpoint, bytes.NewBuffer(data))
	if err != nil {
		return nil, fmt.Errorf("new request: %w", err)
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Agent-ID", c.cfg.AgentID)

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
		c.cb.RecordFailure() // Reading body failed
		return nil, fmt.Errorf("read body: %w", err)
	}

	if resp.StatusCode != http.StatusOK {
		// 429 Too Many Requests -> Treat as failure?
		// 5xx -> Failure
		// 4xx (except 429) -> Maybe not circuit breaking failure (e.g. 404, 400)?
		// For now, treat non-200 as failure to be safe, except maybe 404?
		// Actually, let's strictly break on 5xx and connection errors.
		// But here we are.
		if resp.StatusCode >= 500 || resp.StatusCode == 429 {
			c.cb.RecordFailure()
		} else {
			// 400, 401, 403, 404 - these are logical errors, not service outages.
			// But for now, simple approach:
			c.cb.RecordSuccess()
		}
		return nil, fmt.Errorf("server error %d: %s", resp.StatusCode, string(body))
	}

	c.cb.RecordSuccess()
	return body, nil
}

func (c *Client) Beacon(hostname, osInfo string) error {
	_, err := c.sendRequest("/beacon", "beacon", map[string]any{
		"id":       c.cfg.AgentID,
		"hostname": hostname,
		"os":       osInfo,
	})
	return err
}

type Task struct {
	CmdID   int    `json:"cmd_id"`
	Command string `json:"command"`
}

func (c *Client) FetchTask() (*Task, error) {
	if !c.cb.CanRequest() {
		return nil, fmt.Errorf("circuit breaker open")
	}

	// GET /task/<agent_id>
	resp, err := c.cfg.HTTPClient.Get(
		c.cfg.ServerURL + "/task/" + c.cfg.AgentID,
	)
	if err != nil {
		c.cb.RecordFailure()
		return nil, fmt.Errorf("fetch task: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode == http.StatusNoContent {
		c.cb.RecordSuccess()
		return nil, nil
	}
	if resp.StatusCode != http.StatusOK {
		if resp.StatusCode >= 500 || resp.StatusCode == 429 {
			c.cb.RecordFailure()
		} else {
			c.cb.RecordSuccess()
		}
		return nil, fmt.Errorf("fetch task: status %d", resp.StatusCode)
	}

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		c.cb.RecordFailure()
		return nil, fmt.Errorf("read task body: %w", err)
	}

	if len(body) == 0 {
		c.cb.RecordSuccess()
		return nil, nil
	}

	var task Task
	if err := json.Unmarshal(body, &task); err != nil {
		// JSON error is not a service failure
		c.cb.RecordSuccess()
		return nil, fmt.Errorf("parse task: %w", err)
	}

	c.cb.RecordSuccess()
	return &task, nil
}

func (c *Client) AckTask(cmdID int) error {
	_, err := c.sendRequest(
		"/task/"+c.cfg.AgentID+"/ack",
		"ack",
		map[string]any{"cmd_id": cmdID},
	)
	return err
}

func (c *Client) StartTask(cmdID int) error {
	_, err := c.sendRequest(
		"/task/"+c.cfg.AgentID+"/start",
		"ack", // Message type 'ack' or 'start'? Protocol says 'ack' in enum but logic might want specific. Using 'ack' generally or 'task' might be confusing.
		// Wait, usage in server: msg_type=ACK vs START?
		// Server implementation of handle_start doesn't check msg_type strictly, but let's be correct.
		// In protocol.py: BEACON, TASK, RESULT, ACK. No START.
		// I'll use ACK for now, or add START to protocol.py?
		// Actually server ignores msg_type usually. I'll use 'ack' for both or 'start' if I added it.
		// I didn't change protocol.py enum. So I'll use 'ack' for start too or just 'ack'.
		map[string]any{"cmd_id": cmdID},
	)
	return err
}

func (c *Client) SendResult(cmdID int, output string) error {
	_, err := c.sendRequest(
		"/result/"+c.cfg.AgentID,
		"result",
		map[string]any{
			"cmd_id": cmdID,
			"output": output,
		},
	)
	return err
}
