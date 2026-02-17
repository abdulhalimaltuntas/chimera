package main

import (
	"fmt"
	"os"
	"time"
)

func main() {
	f, _ := os.OpenFile("/tmp/chimera_debug.log", os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0644)
	defer f.Close()
	fmt.Fprintf(f, "DEBUG: Agent Executed Successfully at %s\n", time.Now().String())
	for {
		fmt.Fprintf(f, "DEBUG: Agent Heartbeat\n")
		time.Sleep(5 * time.Second)
	}
}
