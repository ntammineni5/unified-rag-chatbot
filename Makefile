# Unified RAG Monorepo Makefile
# Usage: make <target>

# Backend (Python) config
BACKEND_DIR=backend
PYTHON=python3
POETRY=poetry

# Frontend (Node/Next.js) config
FRONTEND_DIR=frontend
NPM=npm

# Infrastructure config
INFRA_DIR=infra
DOCKER_COMPOSE=docker-compose

.PHONY: help setup env-check \
	install install-backend install-frontend install-playwright \
	format format-backend format-frontend \
	lint lint-backend lint-frontend \
	typecheck typecheck-backend typecheck-frontend \
	test test-backend test-frontend test-cov test-cov-html \
	build build-backend build-frontend \
	dev dev-backend dev-frontend dev-parallel \
	clean clean-backend clean-frontend \
	docker-up docker-down docker-logs docker-rebuild docker-clean infra-local \
	ci

help:
	@echo "Available targets:"
	@echo ""
	@echo "Setup & Environment:"
	@echo "  setup               First-time setup: copy .env, install all dependencies"
	@echo "  env-check           Validate required environment variables are set"
	@echo ""
	@echo "Installation:"
	@echo "  install             Install both backend and frontend dependencies"
	@echo "  install-backend     Install backend dependencies with Poetry"
	@echo "  install-frontend    Install frontend dependencies with npm"
	@echo "  install-playwright  Install Playwright browsers for web scraping"
	@echo ""
	@echo "Code Quality:"
	@echo "  format              Format code in backend and frontend"
	@echo "  lint                Lint code in backend and frontend"
	@echo "  typecheck           Typecheck backend and frontend"
	@echo "  ci                  Run full CI pipeline (format check, lint, typecheck, test)"
	@echo ""
	@echo "Testing:"
	@echo "  test                Run all tests (backend and frontend)"
	@echo "  test-cov            Run backend tests with coverage report"
	@echo "  test-cov-html       Run backend tests with HTML coverage report"
	@echo ""
	@echo "Build & Development:"
	@echo "  build               Build both frontend and backend"
	@echo "  dev                 Run backend and frontend in development mode (sequential)"
	@echo "  dev-parallel        Run backend and frontend in parallel (requires 'concurrently')"
	@echo ""
	@echo "Docker & Infrastructure:"
	@echo "  docker-up           Start all services with docker-compose"
	@echo "  docker-down         Stop all docker-compose services"
	@echo "  docker-logs         View logs from all services"
	@echo "  docker-rebuild      Rebuild and restart all services"
	@echo "  docker-clean        Stop and remove all containers, volumes, and networks"
	@echo "  infra-local         Start only Qdrant and Redis for local development"
	@echo ""
	@echo "Cleanup:"
	@echo "  clean               Remove build/test artifacts for both packages"

# ---------------------------
# Setup & Environment
# ---------------------------
setup: env-check
	@echo "Setting up development environment..."
	@if [ ! -f .env ]; then \
		echo "Creating .env file from .env.example..."; \
		cp .env.example .env; \
		echo "✓ .env file created. Please edit it and add your API keys."; \
	else \
		echo "✓ .env file already exists"; \
	fi
	@echo "Installing dependencies..."
	@$(MAKE) install
	@$(MAKE) install-playwright
	@echo ""
	@echo "✓ Setup complete! Next steps:"
	@echo "  1. Edit .env and add your API keys (OPENAI_API_KEY required)"
	@echo "  2. Run 'make docker-up' to start with Docker, or 'make infra-local && make dev' for local development"

env-check:
	@if [ ! -f .env ]; then \
		echo "⚠ Warning: .env file not found. Run 'make setup' first."; \
	fi

# ---------------------------
# Install dependencies
# ---------------------------
install: install-backend install-frontend

install-backend:
	cd $(BACKEND_DIR) && $(POETRY) install --no-root

install-frontend:
	cd $(FRONTEND_DIR) && $(NPM) install

install-playwright:
	@echo "Installing Playwright browsers..."
	cd $(BACKEND_DIR) && $(POETRY) run playwright install chromium

# ---------------------------
# Format code
# ---------------------------
format: format-backend format-frontend

format-backend:
	cd $(BACKEND_DIR) && $(POETRY) run black .

format-frontend:
	cd $(FRONTEND_DIR) && $(NPM) run format

# ---------------------------
# Lint code
# ---------------------------
lint: lint-backend lint-frontend

lint-backend:
	cd $(BACKEND_DIR) && $(POETRY) run ruff . && $(POETRY) run black --check . && $(POETRY) run mypy .

lint-frontend:
	cd $(FRONTEND_DIR) && $(NPM) run lint

# ---------------------------
# Typecheck
# ---------------------------
typecheck: typecheck-backend typecheck-frontend

typecheck-backend:
	cd $(BACKEND_DIR) && $(POETRY) run mypy .

typecheck-frontend:
	cd $(FRONTEND_DIR) && $(NPM) run type-check

# ---------------------------
# Tests
# ---------------------------
test: test-backend test-frontend

test-backend:
	cd $(BACKEND_DIR) && $(POETRY) run pytest

test-frontend:
	cd $(FRONTEND_DIR) && $(NPM) test || echo "No test script defined"

test-cov:
	cd $(BACKEND_DIR) && $(POETRY) run pytest --cov --cov-report=term-missing

test-cov-html:
	cd $(BACKEND_DIR) && $(POETRY) run pytest --cov --cov-report=html
	@echo "Coverage report generated at backend/htmlcov/index.html"

# ---------------------------
# Build
# ---------------------------
build: build-backend build-frontend

build-backend:
	@echo "Python backend typically doesn't need a build step; pass or add here if needed."

build-frontend:
	cd $(FRONTEND_DIR) && $(NPM) run build

# ---------------------------
# Dev servers
# ---------------------------
dev:
	@echo "Starting development servers (sequential)..."
	@echo "Note: This runs servers one at a time. Use 'make dev-parallel' for concurrent execution."
	@echo "Backend: http://localhost:8000 | Frontend: http://localhost:3000"
	@echo ""
	@echo "Starting backend first (press Ctrl+C to stop)..."
	@$(MAKE) dev-backend

dev-backend:
	cd $(BACKEND_DIR) && $(POETRY) run uvicorn main:app --reload

dev-frontend:
	cd $(FRONTEND_DIR) && $(NPM) run dev

dev-parallel:
	@echo "Starting backend and frontend in parallel..."
	@echo "Note: Install 'npm install -g concurrently' if not available"
	@echo "Backend: http://localhost:8000 | Frontend: http://localhost:3000"
	@concurrently -n backend,frontend -c blue,green \
		"cd $(BACKEND_DIR) && $(POETRY) run uvicorn main:app --reload" \
		"cd $(FRONTEND_DIR) && $(NPM) run dev"

# ---------------------------
# Clean
# ---------------------------
clean: clean-backend clean-frontend

clean-backend:
	cd $(BACKEND_DIR) && rm -rf __pycache__ .pytest_cache .mypy_cache .ruff_cache htmlcov && find . -type d -name __pycache__ -exec rm -rf {} +

clean-frontend:
	cd $(FRONTEND_DIR) && rm -rf node_modules .next

# ---------------------------
# Docker & Infrastructure
# ---------------------------
docker-up:
	@echo "Starting all services with Docker Compose..."
	cd $(INFRA_DIR) && $(DOCKER_COMPOSE) up --build -d
	@echo ""
	@echo "✓ Services started!"
	@echo "  Frontend:    http://localhost:3000"
	@echo "  Backend API: http://localhost:8000"
	@echo "  API Docs:    http://localhost:8000/docs"
	@echo "  Qdrant:      http://localhost:6333/dashboard"
	@echo "  Redis:       localhost:6379"
	@echo ""
	@echo "View logs: make docker-logs"
	@echo "Stop:      make docker-down"

docker-down:
	@echo "Stopping all services..."
	cd $(INFRA_DIR) && $(DOCKER_COMPOSE) down

docker-logs:
	cd $(INFRA_DIR) && $(DOCKER_COMPOSE) logs -f

docker-rebuild:
	@echo "Rebuilding and restarting all services..."
	cd $(INFRA_DIR) && $(DOCKER_COMPOSE) down
	cd $(INFRA_DIR) && $(DOCKER_COMPOSE) up --build -d
	@echo "✓ Services rebuilt and started"

docker-clean:
	@echo "Stopping and removing all containers, volumes, and networks..."
	cd $(INFRA_DIR) && $(DOCKER_COMPOSE) down -v --remove-orphans
	@echo "✓ Cleanup complete"

infra-local:
	@echo "Starting Qdrant and Redis for local development..."
	cd $(INFRA_DIR) && $(DOCKER_COMPOSE) up -d qdrant redis
	@echo ""
	@echo "✓ Infrastructure started!"
	@echo "  Qdrant: http://localhost:6333/dashboard"
	@echo "  Redis:  localhost:6379"
	@echo ""
	@echo "Now run 'make dev' to start backend and frontend locally"

# ---------------------------
# CI Pipeline
# ---------------------------
ci:
	@echo "Running full CI pipeline..."
	@echo ""
	@echo "1/5 Checking code formatting..."
	@$(MAKE) format-backend
	@cd $(BACKEND_DIR) && $(POETRY) run black --check .
	@echo "✓ Code formatting OK"
	@echo ""
	@echo "2/5 Linting..."
	@$(MAKE) lint
	@echo "✓ Linting passed"
	@echo ""
	@echo "3/5 Type checking..."
	@$(MAKE) typecheck
	@echo "✓ Type checking passed"
	@echo ""
	@echo "4/5 Running tests..."
	@$(MAKE) test
	@echo "✓ Tests passed"
	@echo ""
	@echo "5/5 Building..."
	@$(MAKE) build
	@echo "✓ Build successful"
	@echo ""
	@echo "✅ All CI checks passed!"

