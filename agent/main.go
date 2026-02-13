package main

import (
	"context"
	"flag"
	"fmt"
	"log"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"

	"chimera-agent/beacon"
	"chimera-agent/config"
	"chimera-agent/crypto"
	"chimera-agent/executor"
	"chimera-agent/transport"
	"chimera-agent/worker"
)

func main() {
	flag.Parse()

	cfg, err := config.Load()
	if err != nil {
		log.Fatalf("Failed to load config: %v", err)
	}

	if cfg.Key == nil {
		log.Fatal("CHIMERA_KEY environment variable is required")
	}

	agentID, err := generateID()
	if err != nil {
		log.Fatalf("Failed to generate agent ID: %v", err)
	}
	log.Printf("Agent starting... ID: %s", agentID)

	trans, err := transport.New(cfg)
	if err != nil {
		log.Fatalf("Failed to initialize transport: %v", err)
	}

	exec := executor.NewShellExecutor(524288, 5*time.Minute)

	b := beacon.New(trans, cfg, agentID)
	w := worker.New(trans, exec, agentID, cfg.Interval)

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)

	var wg sync.WaitGroup

	wg.Add(1)
	go func() {
		defer wg.Done()
		b.Run(ctx)
	}()

	wg.Add(1)
	go func() {
		defer wg.Done()
		w.Run(ctx)
	}()

	<-sigChan
	log.Println("Shutting down...")
	cancel()
	wg.Wait()
	log.Println("Agent stopped.")
}

func generateID() (string, error) {
	b, err := crypto.GenerateKey()
	if err != nil {
		return "", err
	}
	return fmt.Sprintf("agent-%x", b[:4]), nil
}
