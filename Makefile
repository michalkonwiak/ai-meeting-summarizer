.PHONY: help install install-backend install-frontend dev dev-backend dev-frontend dev-redis dev-ollama stop clean lint format test docker-up docker-down docker-logs check-deps

GREEN  := \033[0;32m
YELLOW := \033[0;33m
RED    := \033[0;31m
NC     := \033[0m # No Color

help: ## Show this help message
	@echo "$(GREEN)AI Meeting Summarizer (Local) - Available Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(YELLOW)%-20s$(NC) %s\n", $$1, $$2}'
	@echo ""

##@ Installation

install: install-backend install-frontend ## Install all dependencies (backend + frontend)
	@echo "$(GREEN)All dependencies installed$(NC)"

install-backend: ## Install backend dependencies with uv
	@echo "$(YELLOW)Installing backend dependencies...$(NC)"
	cd backend && uv venv && . .venv/bin/activate && uv pip install -e ".[dev]"
	@echo "$(GREEN)Backend dependencies installed$(NC)"

install-frontend: ## Install frontend dependencies with npm
	@echo "$(YELLOW)Installing frontend dependencies...$(NC)"
	cd frontend && npm install
	@echo "$(GREEN)Frontend dependencies installed$(NC)"

##@ Setup

setup: ## Initial setup (install deps + create .env files + pull Ollama model)
	@echo "$(YELLOW)Setting up project...$(NC)"
	@make install
	@cd backend && [ ! -f .env ] && cp .env.example .env || echo ".env already exists"
	@cd frontend && [ ! -f .env.local ] && cp .env.example .env.local || echo ".env.local already exists"
	@echo "$(YELLOW)Pulling Ollama model (llama3.1:8b)...$(NC)"
	@ollama pull llama3.1:8b 2>/dev/null || echo "$(RED)Ollama not running. Start it with: ollama serve$(NC)"
	@echo "$(GREEN)Setup complete!$(NC)"

##@ Development

dev: dev-redis dev-ollama dev-backend dev-frontend ## Run everything (Redis + Ollama + Backend + Frontend)

dev-redis: ## Start Redis with Docker
	@echo "$(YELLOW)Starting Redis...$(NC)"
	@docker ps | grep redis > /dev/null 2>&1 || docker run -d -p 6379:6379 --name redis redis:7-alpine
	@echo "$(GREEN)Redis started on port 6379$(NC)"

dev-ollama: ## Ensure Ollama is running
	@echo "$(YELLOW)Checking Ollama...$(NC)"
	@curl -s http://localhost:11434/api/tags > /dev/null 2>&1 && echo "$(GREEN)Ollama is running$(NC)" || echo "$(RED)Ollama not running. Start with: ollama serve$(NC)"

dev-backend: ## Run backend development server
	@echo "$(YELLOW)Starting backend...$(NC)"
	cd backend && . .venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend: ## Run frontend development server
	@echo "$(YELLOW)Starting frontend...$(NC)"
	cd frontend && npm run dev

ollama-pull: ## Pull the default Ollama model
	@echo "$(YELLOW)Pulling Ollama model...$(NC)"
	ollama pull llama3.1:8b
	@echo "$(GREEN)Model pulled$(NC)"

##@ Code Quality

lint: lint-backend lint-frontend ## Run linters for backend and frontend

lint-backend: ## Lint backend code with ruff
	@echo "$(YELLOW)Linting backend...$(NC)"
	cd backend && . .venv/bin/activate && ruff check .

lint-frontend: ## Lint frontend code with eslint
	@echo "$(YELLOW)Linting frontend...$(NC)"
	cd frontend && npm run lint

format: format-backend format-frontend ## Format code for backend and frontend

format-backend: ## Format backend code with ruff
	@echo "$(YELLOW)Formatting backend...$(NC)"
	cd backend && . .venv/bin/activate && ruff format .

format-frontend: ## Format frontend code with prettier
	@echo "$(YELLOW)Formatting frontend...$(NC)"
	cd frontend && npm run format

typecheck: ## Type check backend with mypy
	@echo "$(YELLOW)Type checking backend...$(NC)"
	cd backend && . .venv/bin/activate && mypy app

check: lint typecheck ## Run all quality checks (lint + typecheck)
	@echo "$(GREEN)All checks passed$(NC)"

fix: ## Auto-fix linting issues
	@echo "$(YELLOW)Auto-fixing issues...$(NC)"
	cd backend && . .venv/bin/activate && ruff check . --fix
	cd frontend && npm run lint -- --fix
	@echo "$(GREEN)Auto-fix complete$(NC)"

##@ Docker

docker-up: ## Start all services with Docker Compose
	@echo "$(YELLOW)Starting services with Docker Compose...$(NC)"
	docker-compose up -d
	@echo "$(GREEN)Services started$(NC)"
	@echo "$(YELLOW)Frontend: http://localhost:3000$(NC)"
	@echo "$(YELLOW)Backend: http://localhost:8000$(NC)"
	@echo "$(YELLOW)API Docs: http://localhost:8000/docs$(NC)"
	@echo "$(YELLOW)Ollama: http://localhost:11434$(NC)"
	@echo ""
	@echo "$(YELLOW)NOTE: Pull Ollama model inside container:$(NC)"
	@echo "  docker exec -it ai-meeting-ollama ollama pull llama3.1:8b"

docker-down: ## Stop all Docker Compose services
	@echo "$(YELLOW)Stopping services...$(NC)"
	docker-compose down
	@echo "$(GREEN)Services stopped$(NC)"

docker-logs: ## Show Docker Compose logs
	docker-compose logs -f

docker-build: ## Build Docker images
	@echo "$(YELLOW)Building Docker images...$(NC)"
	docker-compose build
	@echo "$(GREEN)Images built$(NC)"

docker-restart: docker-down docker-up ## Restart all Docker services

##@ Testing

test-backend: ## Run backend tests
	@echo "$(YELLOW)Running backend tests...$(NC)"
	cd backend && . .venv/bin/activate && pytest

test-frontend: ## Run frontend tests
	@echo "$(YELLOW)Running frontend tests...$(NC)"
	cd frontend && npm test

test: test-backend test-frontend ## Run all tests

##@ Cleanup

clean: ## Clean temporary files and caches
	@echo "$(YELLOW)Cleaning temporary files...$(NC)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	cd frontend && rm -rf .next 2>/dev/null || true
	cd backend && rm -rf temp_uploads/* 2>/dev/null || true
	@echo "$(GREEN)Cleanup complete$(NC)"

clean-all: clean ## Clean everything including dependencies
	@echo "$(YELLOW)Cleaning all dependencies...$(NC)"
	cd backend && rm -rf .venv
	cd frontend && rm -rf node_modules
	@echo "$(GREEN)All dependencies removed$(NC)"

##@ Utilities

check-deps: ## Check if required tools are installed
	@echo "$(YELLOW)Checking dependencies...$(NC)"
	@command -v python3 >/dev/null 2>&1 || { echo "$(RED)Python 3 not found$(NC)"; exit 1; }
	@command -v node >/dev/null 2>&1 || { echo "$(RED)Node.js not found$(NC)"; exit 1; }
	@command -v docker >/dev/null 2>&1 || { echo "$(RED)Docker not found$(NC)"; exit 1; }
	@command -v ffmpeg >/dev/null 2>&1 || { echo "$(RED)ffmpeg not found$(NC)"; exit 1; }
	@command -v uv >/dev/null 2>&1 || { echo "$(RED)uv not found. Install: curl -LsSf https://astral.sh/uv/install.sh | sh$(NC)"; exit 1; }
	@command -v ollama >/dev/null 2>&1 || { echo "$(RED)ollama not found. Install: https://ollama.ai$(NC)"; exit 1; }
	@echo "$(GREEN)All required tools found$(NC)"

redis-cli: ## Open Redis CLI
	@docker exec -it redis redis-cli

health: ## Check health of all services
	@echo "$(YELLOW)Checking service health...$(NC)"
	@curl -s http://localhost:8000/health | python3 -m json.tool 2>/dev/null || echo "$(RED)Backend not responding$(NC)"
	@curl -s http://localhost:3000 > /dev/null && echo "$(GREEN)Frontend: OK$(NC)" || echo "$(RED)Frontend: Not responding$(NC)"
	@redis-cli ping > /dev/null 2>&1 && echo "$(GREEN)Redis: OK$(NC)" || echo "$(RED)Redis: Not responding$(NC)"
	@curl -s http://localhost:11434/api/tags > /dev/null 2>&1 && echo "$(GREEN)Ollama: OK$(NC)" || echo "$(RED)Ollama: Not responding$(NC)"

##@ Production

build: ## Build production version
	@echo "$(YELLOW)Building production version...$(NC)"
	cd frontend && npm run build
	@echo "$(GREEN)Production build complete$(NC)"

start-prod: ## Start production server (frontend)
	@echo "$(YELLOW)Starting production server...$(NC)"
	cd frontend && npm run start

##@ Information

info: ## Show project information
	@echo "$(GREEN)AI Meeting Summarizer (Local Mode)$(NC)"
	@echo ""
	@echo "$(YELLOW)Backend:$(NC)"
	@cd backend && . .venv/bin/activate && python --version
	@echo ""
	@echo "$(YELLOW)Frontend:$(NC)"
	@cd frontend && node --version
	@echo ""
	@echo "$(YELLOW)Services:$(NC)"
	@docker ps | grep redis || echo "Redis: not running"
	@curl -s http://localhost:11434/api/tags > /dev/null 2>&1 && echo "Ollama: running" || echo "Ollama: not running"

version: ## Show versions of all tools
	@echo "Python: $$(python3 --version)"
	@echo "Node: $$(node --version)"
	@echo "npm: $$(npm --version)"
	@echo "Docker: $$(docker --version)"
	@echo "ffmpeg: $$(ffmpeg -version 2>&1 | head -n1)"
	@echo "uv: $$(uv --version 2>/dev/null || echo 'not installed')"
	@echo "ollama: $$(ollama --version 2>/dev/null || echo 'not installed')"
