package transport

import (
	"testing"
	"time"
)

func TestCircuitBreaker(t *testing.T) {
	cb := NewCircuitBreaker(2, 100*time.Millisecond)

	
	if !cb.CanRequest() {
		t.Fatal("Expected CB to be closed initially")
	}

	
	cb.RecordFailure()
	if !cb.CanRequest() {
		t.Fatal("Expected CB to be closed after 1 failure")
	}

	
	cb.RecordFailure()
	if cb.CanRequest() {
		t.Fatal("Expected CB to be open after 2 failures")
	}

	
	time.Sleep(150 * time.Millisecond)

	
	if !cb.CanRequest() {
		t.Fatal("Expected CB to be half-open (allow request) after timeout")
	}

	
	cb.RecordSuccess()
	if !cb.CanRequest() {
		t.Fatal("Expected CB to be closed after success")
	}
}
