.PHONY: dev dev-detached stop logs test lint typecheck migrate migrate-create seed clean help

# Default target
help:
	@echo "AuctionMitra - Available commands:"
	@echo "  make dev              - Start all services with docker-compose (foreground)"
	@echo "  make dev-detached     - Start all services in background"
	@echo "  make stop             - Stop all services"
	@echo "  make logs             - View logs from all services"
	@echo "  make test             - Run all tests"
	@echo "  make lint             - Run linters (ruff, eslint)"
	@echo "  make typecheck        - Run type checks (mypy, tsc)"
	@echo "  make migrate          - Run database migrations"
	@echo "  make migrate-create   - Create new migration (usage: make migrate-create name=add_field)"
	@echo "  make seed             - Seed database with initial data"
	@echo "  make clean            - Remove containers, volumes, and build artifacts"
	@echo "  make ci               - Run full CI pipeline (lint, typecheck, test)"

# Development
dev:
	docker-compose up --build

dev-detached:
	docker-compose up --build -d

stop:
	docker-compose down

logs:
	docker-compose logs -f

# Backend commands (run inside backend container)
backend-shell:
	docker-compose exec backend bash

backend-logs:
	docker-compose logs -f backend

# Database
migrate:
	docker-compose exec backend alembic upgrade head

migrate-create:
	@if [ -z "$(name)" ]; then echo "Usage: make migrate-create name=migration_name"; exit 1; fi
	docker-compose exec backend alembic revision --autogenerate -m "$(name)"

seed:
	docker-compose exec backend python -m app.db.seed

# Testing
test: test-backend

test-backend:
	docker-compose exec backend pytest -v

test-scrapers:
	docker-compose exec backend pytest scrapers/ -v

test-web:
	cd web && npm test

test-mobile:
	cd mobile && npm test

# Linting
lint: lint-backend

lint-backend:
	docker-compose exec backend ruff check .
	docker-compose exec backend ruff format --check .

lint-web:
	cd web && npm run lint

lint-mobile:
	cd mobile && npm run lint

lint-shared:
	cd shared && npm run lint

# Type checking
typecheck: typecheck-backend

typecheck-backend:
	docker-compose exec backend mypy .

typecheck-web:
	cd web && npm run typecheck

typecheck-mobile:
	cd mobile && npm run typecheck

typecheck-shared:
	cd shared && npm run typecheck

# CI Pipeline
ci: lint typecheck test

# Cleanup
clean:
	docker-compose down -v
	docker system prune -f
	rm -rf backend/.pytest_cache backend/__pycache__ backend/**/__pycache__
	rm -rf web/node_modules web/.next web/dist
	rm -rf mobile/node_modules mobile/.expo mobile/dist
	rm -rf shared/node_modules shared/dist