PYTHON ?= python3
.PHONY: test check up down

test:
	$(PYTHON) -m pytest -q

check: test
	$(PYTHON) -m compileall -q core api_v1

up:
	docker compose -f docker-compose.dev.yml up --build -d

down:
	docker compose -f docker-compose.dev.yml down
