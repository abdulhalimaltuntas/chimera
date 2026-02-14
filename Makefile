.PHONY: build test clean agent serv

build:
	cd agent && go build -o chimera-agent .

test:
	./.venv/bin/python3 tests/integration_test.py

clean:
	rm -f agent/chimera-agent agent.log server.log agent.pid server.pid

agent:
	bash start_agent.sh

serv:
	bash start_server.sh
