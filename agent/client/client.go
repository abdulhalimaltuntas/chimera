package client

import (
	"encoding/json"
	"fmt"
	"net/http"
	"time"

	"chimera-agent/common/protocol"
	"chimera-agent/transport"
)

type Config struct {
	ServerURL string
	AgentID   string

	BeaconInterval time.Duration
	RequestTimeout time.Duration
	HTTPClient     *http.Client 

	
	CACert        string
	Cert          string
	KeyFile       string
	CACertContent string
	CertContent   string
	KeyContent    string
}

type Client struct {
	cfg       Config
	transport *transport.Client
}

func New(cfg Config) *Client {
	tCfg := transport.Config{
		ServerURL:      cfg.ServerURL,
		AgentID:        cfg.AgentID,
		RequestTimeout: cfg.RequestTimeout,
		HTTPClient:     cfg.HTTPClient,
		CACert:         cfg.CACert,
		Cert:           cfg.Cert,
		KeyFile:        cfg.KeyFile,
		CACertContent:  cfg.CACertContent,
		CertContent:    cfg.CertContent,
		KeyContent:     cfg.KeyContent,
	}

	return &Client{
		cfg:       cfg,
		transport: transport.New(tCfg),
	}
}

func (c *Client) Beacon(hostname, osInfo string) error {
	payload := map[string]any{
		"id":       c.cfg.AgentID,
		"hostname": hostname,
		"os":       osInfo,
	}

	_, err := c.transport.Post(protocol.EndpointBeacon, payload)
	return err
}

type Task struct {
	CmdID   int    `json:"cmd_id"`
	Command string `json:"command"`
}

func (c *Client) FetchTask() (*Task, error) {
	
	body, err := c.transport.Get(protocol.EndpointTask + c.cfg.AgentID)
	if err != nil {
		return nil, err
	}
	if len(body) == 0 {
		return nil, nil 
	}

	var task Task
	if err := json.Unmarshal(body, &task); err != nil {
		return nil, fmt.Errorf("parse task: %w", err)
	}

	return &task, nil
}

func (c *Client) AckTask(cmdID int) error {
	
	
	_, err := c.transport.Post(
		protocol.EndpointTask+c.cfg.AgentID+"/ack",
		map[string]any{"cmd_id": cmdID},
	)
	return err
}

func (c *Client) StartTask(cmdID int) error {
	
	
	_, err := c.transport.Post(
		protocol.EndpointTask+c.cfg.AgentID+"/start",
		map[string]any{"cmd_id": cmdID},
	)
	return err
}

func (c *Client) SendResult(cmdID int, output string) error {
	
	_, err := c.transport.Post(
		protocol.EndpointResult+c.cfg.AgentID,
		map[string]any{
			"cmd_id": cmdID,
			"output": output,
		},
	)
	return err
}
