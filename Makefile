.PHONY: help up down build test lint format verify migrate demo-users

help:
	@echo "Available commands:"
	@echo "  make up          - Start all docker containers in background"
	@echo "  make down        - Stop all docker containers"
	@echo "  make build       - Rebuild docker containers"
	@echo "  make test        - Run test suite with pytest"
	@echo "  make lint        - Run ruff linter"
	@echo "  make format      - Run ruff formatter"
	@echo "  make verify      - Run linter, Django checks and full test suite"
	@echo "  make migrate     - Apply Django database migrations"
	@echo "  make demo-users  - Seed initial demo users"

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

test:
	pytest

lint:
	ruff check apps config tests

format:
	ruff format apps config tests

verify: lint test
	python manage.py check
	python scripts/verify_styleguide.py

migrate:
	python manage.py migrate

demo-users:
	python manage.py create_demo_users
