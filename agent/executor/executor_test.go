package executor

import (
	"context"
	"strings"
	"testing"
	"time"
)

func TestShellExecutorBasic(t *testing.T) {
	e := NewShellExecutor(1024, 10*time.Second)
	result := e.Execute(context.Background(), "echo hello")

	if result.ExitCode != 0 {
		t.Fatalf("expected exit code 0, got %d", result.ExitCode)
	}
	if !strings.Contains(result.Output, "hello") {
		t.Fatalf("expected output to contain 'hello', got %q", result.Output)
	}
}

func TestShellExecutorEmptyCommand(t *testing.T) {
	e := NewShellExecutor(1024, 10*time.Second)
	result := e.Execute(context.Background(), "")

	if result.ExitCode != 1 {
		t.Fatalf("expected exit code 1 for empty command, got %d", result.ExitCode)
	}
}

func TestShellExecutorOutputTruncation(t *testing.T) {
	e := NewShellExecutor(10, 10*time.Second)
	result := e.Execute(context.Background(), "echo 'this is a long output string'")

	if !strings.Contains(result.Output, "TRUNCATED") {
		t.Fatalf("expected truncation marker, got %q", result.Output)
	}
}

func TestShellExecutorTimeout(t *testing.T) {
	e := NewShellExecutor(1024, 500*time.Millisecond)
	result := e.Execute(context.Background(), "sleep 10")

	if !result.TimedOut {
		t.Fatal("expected timeout")
	}
	if !strings.Contains(result.Output, "TIMEOUT") {
		t.Fatalf("expected timeout marker, got %q", result.Output)
	}
}

func TestShellExecutorContextCancel(t *testing.T) {
	e := NewShellExecutor(1024, 10*time.Second)
	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	result := e.Execute(ctx, "sleep 10")
	if result.ExitCode == 0 {
		t.Fatal("expected non-zero exit code on cancelled context")
	}
}

func TestShellExecutorNonZeroExit(t *testing.T) {
	e := NewShellExecutor(1024, 10*time.Second)
	result := e.Execute(context.Background(), "exit 42")

	if result.ExitCode != 42 {
		t.Fatalf("expected exit code 42, got %d", result.ExitCode)
	}
}

func TestNewShellExecutorDefaults(t *testing.T) {
	e := NewShellExecutor(0, 0)
	if e.MaxOutputBytes != 524288 {
		t.Fatalf("expected default MaxOutputBytes 524288, got %d", e.MaxOutputBytes)
	}
	if e.Timeout != 5*time.Minute {
		t.Fatalf("expected default Timeout 5m, got %v", e.Timeout)
	}
}
