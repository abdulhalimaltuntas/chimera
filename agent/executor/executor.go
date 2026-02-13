package executor

import (
	"context"
	"fmt"
	"os/exec"
	"runtime"
	"strings"
	"time"
)

type Result struct {
	Output   string
	ExitCode int
	TimedOut bool
}

type Executor interface {
	Execute(ctx context.Context, command string) Result
}

type ShellExecutor struct {
	MaxOutputBytes int
	Timeout        time.Duration
}

func NewShellExecutor(maxOutput int, timeout time.Duration) *ShellExecutor {
	if maxOutput <= 0 {
		maxOutput = 524288
	}
	if timeout <= 0 {
		timeout = 5 * time.Minute
	}
	return &ShellExecutor{
		MaxOutputBytes: maxOutput,
		Timeout:        timeout,
	}
}

func (e *ShellExecutor) Execute(ctx context.Context, command string) Result {
	parts := strings.Fields(command)
	if len(parts) == 0 {
		return Result{Output: "(empty command)", ExitCode: 1}
	}

	execCtx, cancel := context.WithTimeout(ctx, e.Timeout)
	defer cancel()

	var cmd *exec.Cmd
	if runtime.GOOS == "windows" {
		cmd = exec.CommandContext(execCtx, "cmd", "/C", command)
	} else {
		cmd = exec.CommandContext(execCtx, "sh", "-c", command)
	}

	out, err := cmd.CombinedOutput()

	timedOut := execCtx.Err() == context.DeadlineExceeded

	output := string(out)
	if len(output) > e.MaxOutputBytes {
		output = output[:e.MaxOutputBytes] + fmt.Sprintf("\n[TRUNCATED: output exceeded %d bytes]", e.MaxOutputBytes)
	}

	if err != nil {
		exitCode := 1
		if exitErr, ok := err.(*exec.ExitError); ok {
			exitCode = exitErr.ExitCode()
		}
		if timedOut {
			return Result{
				Output:   output + "\n[TIMEOUT: execution exceeded deadline]",
				ExitCode: exitCode,
				TimedOut: true,
			}
		}
		return Result{
			Output:   fmt.Sprintf("%s\nError: %v", output, err),
			ExitCode: exitCode,
		}
	}

	return Result{Output: output, ExitCode: 0}
}
