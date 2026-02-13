package beacon

import (
	"context"
	"log"
	"os"
	"runtime"
	"time"

	"chimera-agent/config"
	"chimera-agent/transport"
)

type Beacon struct {
	t   *transport.Transport
	cfg *config.Config
	id  string
}

func New(t *transport.Transport, cfg *config.Config, id string) *Beacon {
	return &Beacon{
		t:   t,
		cfg: cfg,
		id:  id,
	}
}

func (b *Beacon) Run(ctx context.Context) {
	ticker := time.NewTicker(b.cfg.Interval)
	defer ticker.Stop()

	hostname, _ := os.Hostname()

	payload := map[string]string{
		"id":       b.id,
		"hostname": hostname,
		"os":       runtime.GOOS,
	}

	b.send(payload)

	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			b.send(payload)
		}
	}
}

func (b *Beacon) send(payload interface{}) {
	_, err := b.t.Request("POST", "beacon", "beacon", payload)
	if err != nil {
		log.Printf("[Beacon] Error: %v", err)
	} else {
		log.Printf("[Beacon] Sent")
	}
}
