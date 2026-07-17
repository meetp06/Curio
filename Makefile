# Curio dev shortcuts. Loads variables from .env (copy .env.example -> .env first).
# `-include` = don't error if .env is missing; `export` = pass vars to recipes.
-include .env
export

# Path to venv tools, relative to the backend/ dir the recipes cd into.
BIN := .venv/bin

.PHONY: help install eval latency test services stop backend frontend run

help:
	@echo "Curio targets:"
	@echo "  make install    - create backend venv + deps, install frontend deps"
	@echo "  make eval        - generate + hand-grade ladders (the quality gate; free on Groq)"
	@echo "  make latency     - run the 30-second-bar test (needs a provider key)"
	@echo "  make test        - run the backend test suite"
	@echo "  make services    - start Postgres + Qdrant via Docker (needs Docker running)"
	@echo "  make stop        - stop the Docker services"
	@echo "  make backend     - run the FastAPI backend on :8000"
	@echo "  make frontend    - run the Next.js frontend on :3000"
	@echo "  make run         - services + reminder to start backend and frontend"

install:
	cd backend && python3 -m venv .venv
	cd backend && $(BIN)/pip install --upgrade pip && $(BIN)/pip install -e ".[dev]"
	cd frontend && npm install

# The quality gate. Free on Groq (LLM_PROVIDER=groq). Needs GROQ_API_KEY (or an
# ANTHROPIC_API_KEY with LLM_PROVIDER=anthropic). Does NOT need Docker/Postgres/Qdrant.
eval:
	cd backend && $(BIN)/python -m evals.run_eval
	cd backend && $(BIN)/python -m evals.grade

latency:
	cd backend && $(BIN)/pytest -m latency -v

test:
	cd backend && $(BIN)/pytest -q

services:
	docker compose up -d

stop:
	docker compose down

backend:
	cd backend && $(BIN)/python -m uvicorn curio.api:app --port 8000 --reload

frontend:
	cd frontend && npm run dev

run: services
	@echo ""
	@echo "Postgres + Qdrant are up. Now, in two terminals:"
	@echo "  make backend     # FastAPI on :8000"
	@echo "  make frontend    # Next.js on :3000"
