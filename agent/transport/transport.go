package transport

import (
	"bytes"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"fmt"
	"image"
	"image/png"
	"io"
	"net/http"
	"os"
	"time"

	"chimera-agent/config"
	"chimera-agent/crypto"
	"chimera-agent/stego"
)

type Transport struct {
	client    *http.Client
	cfg       *config.Config
	carrier   image.Image
	serverURL string
}

func New(cfg *config.Config) (*Transport, error) {
	carrier := image.NewNRGBA(image.Rect(0, 0, 512, 512))

	tlsConfig := &tls.Config{
		InsecureSkipVerify: true,
	}

	if cfg.CACert != "" {
		caCert, err := os.ReadFile(cfg.CACert)
		if err == nil {
			caCertPool := x509.NewCertPool()
			if caCertPool.AppendCertsFromPEM(caCert) {
				tlsConfig.RootCAs = caCertPool
				tlsConfig.InsecureSkipVerify = false
			}
		}
	}

	if cfg.Cert != "" && cfg.KeyFile != "" {
		cert, err := tls.LoadX509KeyPair(cfg.Cert, cfg.KeyFile)
		if err == nil {
			tlsConfig.Certificates = []tls.Certificate{cert}
		}
	}

	httpClient := &http.Client{
		Timeout: 30 * time.Second,
		Transport: &http.Transport{
			TLSClientConfig: tlsConfig,
		},
	}

	return &Transport{
		client:    httpClient,
		cfg:       cfg,
		carrier:   carrier,
		serverURL: cfg.ServerURL,
	}, nil
}

func (t *Transport) Request(method, endpoint, msgType string, payload interface{}) ([]byte, error) {
	var bodyReader io.Reader

	if payload != nil {
		envData, err := json.Marshal(map[string]interface{}{
			"ver":  1,
			"type": msgType,
			"ts":   time.Now().UnixMilli(),
			"data": payload,
		})
		if err != nil {
			return nil, fmt.Errorf("marshal envelope: %w", err)
		}

		encrypted, err := crypto.Encrypt(envData, t.cfg.Key)
		if err != nil {
			return nil, fmt.Errorf("encrypt: %w", err)
		}

		carrierCopy := t.cloneCarrier()
		stegoImg, err := stego.Embed(carrierCopy, encrypted)
		if err != nil {
			return nil, fmt.Errorf("stego embed: %w", err)
		}

		var buf bytes.Buffer
		if err := png.Encode(&buf, stegoImg); err != nil {
			return nil, fmt.Errorf("png encode: %w", err)
		}
		bodyReader = &buf
	}

	url := fmt.Sprintf("%s/%s", t.serverURL, endpoint)
	req, err := http.NewRequest(method, url, bodyReader)
	if err != nil {
		return nil, fmt.Errorf("create request: %w", err)
	}

	if payload != nil {
		req.Header.Set("Content-Type", "image/png")
	}

	resp, err := t.client.Do(req)
	if err != nil {
		return nil, fmt.Errorf("http do: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode == http.StatusNoContent {
		return nil, nil
	}

	if resp.StatusCode != http.StatusOK {
		body, _ := io.ReadAll(resp.Body)
		return nil, fmt.Errorf("server error %d: %s", resp.StatusCode, string(body))
	}

	respBody, err := io.ReadAll(resp.Body)
	if err != nil {
		return nil, fmt.Errorf("read response: %w", err)
	}

	if len(respBody) == 0 {
		return nil, nil
	}

	respImg, _, err := image.Decode(bytes.NewReader(respBody))
	if err != nil {
		return nil, fmt.Errorf("decode response image: %w (body: %s)", err, string(respBody))
	}

	extracted, err := stego.Extract(respImg)
	if err != nil {
		return nil, fmt.Errorf("stego extract: %w", err)
	}

	decrypted, err := crypto.Decrypt(extracted, t.cfg.Key, t.cfg.KeyPrev)
	if err != nil {
		return nil, fmt.Errorf("decrypt: %w", err)
	}

	return decrypted, nil
}

func (t *Transport) cloneCarrier() image.Image {
	return t.carrier
}
