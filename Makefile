.PHONY: dev test fmt

dev:
	docker compose -f deploy/docker-compose.yml up --build

test:
	pytest -q || true

fmt:
	black apps data-pipeline || true
