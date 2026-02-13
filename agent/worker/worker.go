package worker

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"time"

	"chimera-agent/executor"
	"chimera-agent/transport"
)

type Worker struct {
	t        *transport.Transport
	exec     executor.Executor
	agentID  string
	interval time.Duration
}

func New(t *transport.Transport, exec executor.Executor, agentID string, interval time.Duration) *Worker {
	return &Worker{
		t:        t,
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
	endpoint := fmt.Sprintf("task/%s", w.agentID)
	resp, err := w.t.Request("GET", endpoint, "task", nil)
	if err != nil {
		return false
	}

	if resp == nil {
		return false
	}

	var envelope struct {
		Payload map[string]interface{} `json:"data"`
	}

	if err := json.Unmarshal(resp, &envelope); err != nil {
		log.Printf("[Worker] Invalid envelope JSON: %v", err)
		return false
	}

	if envelope.Payload == nil {
		return false
	}

	cmdIDFloat, ok := envelope.Payload["cmd_id"].(float64)
	if !ok {
		return false
	}
	cmdID := int(cmdIDFloat)

	command, ok := envelope.Payload["command"].(string)
	if !ok {
		return false
	}

	log.Printf("[Worker] Executing task %d: %s", cmdID, command)

	result := w.exec.Execute(ctx, command)
	output := result.Output

	resPayload := map[string]interface{}{
		"cmd_id": cmdID,
		"output": output,
	}

	endpoint = fmt.Sprintf("result/%s", w.agentID)
	if _, err := w.t.Request("POST", endpoint, "result", resPayload); err != nil {
		log.Printf("[Worker] Failed to send result: %v", err)
	} else {
		log.Printf("[Worker] Result sent for task %d", cmdID)
	}

	return true
}
