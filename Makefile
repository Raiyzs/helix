.PHONY: up down dev logs shell-backend shell-db reset

up:
	cp -n .env.example .env 2>/dev/null || true
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f backend

dev-backend:
	cd backend && uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm install && npm run dev

shell-backend:
	docker compose exec backend bash

shell-db:
	docker compose exec postgres psql -U helix helix

reset:
	docker compose down -v
	docker compose up -d --build

lint:
	cd backend && python -m ruff check app/

.DEFAULT_GOAL := up
