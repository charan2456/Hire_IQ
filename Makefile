# =============================================
# Makefile
# Common development and deployment commands
# =============================================

.PHONY: help install dev api frontend docker-up docker-down test lint clean

PYTHON ?= python3
PIP ?= pip

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# --- Setup ---
install: ## Install all dependencies
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

# --- Development ---
dev: ## Start API + Frontend for local development
	@echo "Starting HireIQ..."
	@make api &
	@sleep 2
	@make frontend

api: ## Start FastAPI backend (dev mode)
	PYTHONPATH=. uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

frontend: ## Start Streamlit frontend
	PYTHONPATH=. streamlit run frontend/app.py --server.port 8501

# --- Docker ---
docker-up: ## Start all services via Docker Compose
	docker compose up --build -d
	@echo "✅ HireIQ is running!"
	@echo "   API:      http://localhost:8000"
	@echo "   Docs:     http://localhost:8000/docs"
	@echo "   Frontend: http://localhost:8501"

docker-down: ## Stop all services
	docker compose down

docker-logs: ## View logs
	docker compose logs -f

docker-restart: ## Restart all services
	docker compose down && docker compose up --build -d

# --- Testing ---
test: ## Run all tests
	PYTHONPATH=. $(PYTHON) -m pytest tests/ -v --tb=short

test-cov: ## Run tests with coverage
	PYTHONPATH=. $(PYTHON) -m pytest tests/ -v --tb=short --cov=src --cov-report=html

# --- Database ---
db-migrate: ## Run Alembic migrations
	PYTHONPATH=. alembic upgrade head

db-revision: ## Create a new migration
	PYTHONPATH=. alembic revision --autogenerate -m "$(MSG)"

# --- Utilities ---
lint: ## Run linting
	$(PYTHON) -m flake8 src/ --max-line-length=120 --ignore=E501

clean: ## Clean generated files
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache htmlcov .coverage
	rm -rf data/chroma/*

health: ## Check API health
	curl -s http://localhost:8000/api/v1/health | python -m json.tool
