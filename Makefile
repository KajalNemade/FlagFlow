.PHONY: up down logs shell-backend shell-frontend migrate seed test clean build

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

logs-backend:
	docker compose logs -f backend

logs-frontend:
	docker compose logs -f frontend

shell-backend:
	docker compose exec backend bash

shell-frontend:
	docker compose exec frontend sh

migrate:
	docker compose exec backend bash -c "PYTHONPATH=/app alembic upgrade head"

seed:
	docker compose exec backend bash -c "PYTHONPATH=/app python -m app.seed"

test-backend:
	docker compose exec backend bash -c "PYTHONPATH=/app pytest tests/ -v"

test-sdk:
	cd sdk/python && python -m pytest tests/ -v

clean:
	docker compose down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true

ps:
	docker compose ps

health:
	@echo "Backend:" && curl -sf http://localhost:8000/api/health | python3 -m json.tool || echo "DOWN"
	@echo "Frontend:" && curl -sf http://localhost:3000 > /dev/null && echo "UP" || echo "DOWN"

open:
	@echo "Opening http://localhost:3000"
	open http://localhost:3000 2>/dev/null || xdg-open http://localhost:3000 2>/dev/null || true
