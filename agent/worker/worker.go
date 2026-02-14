package worker

import (
	"context"
	"log"
	"time"

	"chimera-agent/client"
	"chimera-agent/executor"
)

type Worker struct {
	client   *client.Client
	exec     executor.Executor
	agentID  string
	interval time.Duration
}

func New(c *client.Client, exec executor.Executor, agentID string, interval time.Duration) *Worker {
	return &Worker{
		client:   c,
		exec:     exec,
		agentID:  agentID,
		interval: interval,
	}
}

func (w *Worker) Run(ctx context.Context) {
	minInterval := 1 * time.Second
	maxInterval := w.interval
	if maxInterval < minInterval {
		maxInterval = minInterval
	}

	currentInterval := minInterval

	for {
		start := time.Now()
		didWork := w.checkTask(ctx)
		duration := time.Since(start)

		if didWork {
			currentInterval = minInterval
		} else {
			currentInterval = time.Duration(float64(currentInterval) * 1.5)
			if currentInterval > maxInterval {
				currentInterval = maxInterval
			}
		}

		sleepTime := currentInterval
		if didWork && duration < currentInterval {
			sleepTime = currentInterval - duration
		}

		select {
		case <-ctx.Done():
			return
		case <-time.After(sleepTime):
			continue
		}
	}
}

func (w *Worker) checkTask(ctx context.Context) bool {
	// 1. Fetch Task
	task, err := w.client.FetchTask()
	if err != nil {
		log.Printf("[Worker] Fetch error: %v", err)
		return false
	}
	if task == nil {
		return false
	}

	log.Printf("[Worker] Received task %d: %s", task.CmdID, task.Command)

	// 2. Ack Task
	if err := w.client.AckTask(task.CmdID); err != nil {
		log.Printf("[Worker] Failed to ACK task %d: %v", task.CmdID, err)
		// We could continue, but server might re-dispatch. Let's continue carefully.
	} else {
		log.Printf("[Worker] ACK sent for task %d", task.CmdID)
	}

	// 3. Start Task (Signal Execution)
	if err := w.client.StartTask(task.CmdID); err != nil {
		log.Printf("[Worker] Failed to signal START task %d: %v", task.CmdID, err)
	} else {
		log.Printf("[Worker] START sent for task %d", task.CmdID)
	}

	// 4. Execute
	result := w.exec.Execute(ctx, task.Command)

	// 5. Send Result
	if err := w.client.SendResult(task.CmdID, result.Output); err != nil {
		log.Printf("[Worker] Failed to send result for task %d: %v", task.CmdID, err)
	} else {
		log.Printf("[Worker] Result sent for task %d", task.CmdID)
	}

	return true
}
