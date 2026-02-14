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
	"chimera-agent/client"
	"chimera-agent/config"
	"chimera-agent/crypto"
	"chimera-agent/executor"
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

	// Initialize Client (High-level)
	clientCfg := client.Config{
		ServerURL:   cfg.ServerURL,
		AgentID:     agentID,
		Key:         cfg.Key,
		KeyPrev:     cfg.KeyPrev,
		BeaconSleep: cfg.Interval, // Mapping Interval to BeaconSleep
		CACert:      cfg.CACert,
		Cert:        cfg.Cert,
		KeyFile:     cfg.KeyFile,
	}
	c := client.New(clientCfg)

	exec := executor.NewShellExecutor(524288, 5*time.Minute)

	// Beacon uses client
	b := beacon.New(c, cfg, agentID)

	// Worker uses client
	w := worker.New(c, exec, agentID, cfg.Interval)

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
