package main

import (
	"context"
	"crypto/rand"
	"flag"
	"fmt"
	"log/slog"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"

	"chimera-agent/beacon"
	"chimera-agent/client"
	"chimera-agent/config"
	"chimera-agent/executor"
	"chimera-agent/worker"
)

func main() {
	var jsonLog bool
	flag.BoolVar(&jsonLog, "json", false, "Enable JSON logging")
	flag.Parse()

	setupLogger(jsonLog)

	if err := run(); err != nil {
		slog.Error("Agent failed", "error", err)
		os.Exit(1)
	}
	slog.Info("Agent exited successfully")
}

func setupLogger(json bool) {
	opts := &slog.HandlerOptions{
		Level: slog.LevelInfo,
	}
	var handler slog.Handler
	if json {
		handler = slog.NewJSONHandler(os.Stdout, opts)
	} else {
		handler = slog.NewTextHandler(os.Stdout, opts)
	}
	logger := slog.New(handler)
	slog.SetDefault(logger)
}

func run() error {
	cfg, err := config.Load()
	if err != nil {
		return fmt.Errorf("failed to load config: %w", err)
	}

	var agentID string

	if cfg.AgentID != "" {
		agentID = cfg.AgentID
		slog.Info("Using configured Agent ID", "id", agentID)
	} else {
		var errGen error
		agentID, errGen = generateID()
		if errGen != nil {
			return fmt.Errorf("failed to generate agent ID: %w", errGen)
		}
		slog.Info("Generated random Agent ID", "id", agentID)
	}

	slog.Info("Agent starting", "id", agentID, "server", cfg.ServerURL)

	// Initialize Client (High-level)
	clientCfg := client.Config{
		ServerURL:      cfg.ServerURL,
		AgentID:        agentID,
		BeaconInterval: cfg.BeaconInterval,
		RequestTimeout: cfg.RequestTimeout,
		CACert:         cfg.CACert,
		Cert:           cfg.Cert,
		KeyFile:        cfg.KeyFile,
		CACertContent:  cfg.CACertContent,
		CertContent:    cfg.CertContent,
		KeyContent:     cfg.KeyContent,
		HTTPClient:     nil, // LET client.New initialize it
	}
	c := client.New(clientCfg)

	exec := executor.NewShellExecutor(cfg.MaxBufferSize, 5*time.Minute)

	// Beacon uses client
	b := beacon.New(c, cfg, agentID)

	// Worker uses client
	w := worker.New(c, exec, agentID, cfg.BeaconInterval)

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

	select {
	case sig := <-sigChan:
		slog.Info("Received signal, shutting down...", "signal", sig)
	case <-ctx.Done():
		slog.Info("Context cancelled, shutting down...")
	}

	cancel()

	// Wait for shutdown with timeout
	done := make(chan struct{})
	go func() {
		wg.Wait()
		close(done)
	}()

	select {
	case <-done:
		slog.Info("Shutdown complete")
	case <-time.After(cfg.ShutdownTimeout):
		return fmt.Errorf("shutdown timed out after %s", cfg.ShutdownTimeout)
	}

	return nil
}

func generateID() (string, error) {
	b := make([]byte, 4)
	if _, err := rand.Read(b); err != nil {
		return "", err
	}
	return fmt.Sprintf("agent-%x", b), nil
}
