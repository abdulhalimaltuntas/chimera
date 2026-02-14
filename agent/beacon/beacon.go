package beacon

import (
	"context"
	"log"
	"os"
	"runtime"
	"time"

	"chimera-agent/client"
	"chimera-agent/config"
)

type Beacon struct {
	client *client.Client
	cfg    *config.Config
	id     string
}

func New(c *client.Client, cfg *config.Config, id string) *Beacon {
	return &Beacon{
		client: c,
		cfg:    cfg,
		id:     id,
	}
}

func (b *Beacon) Run(ctx context.Context) {
	ticker := time.NewTicker(b.cfg.Interval)
	defer ticker.Stop()

	hostname, _ := os.Hostname()
	osInfo := runtime.GOOS

	// Initial beacon
	b.send(hostname, osInfo)

	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			b.send(hostname, osInfo)
		}
	}
}

func (b *Beacon) send(hostname, osInfo string) {
	if err := b.client.Beacon(hostname, osInfo); err != nil {
		log.Printf("[Beacon] Error: %v", err)
	} else {
		log.Printf("[Beacon] Sent")
	}
}
