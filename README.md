# Smart Inventory Management System

Commercial-grade, full-stack Inventory Management System built with **React**, **TypeScript**, **Tailwind CSS**, **FastAPI**, and **PostgreSQL 16**.

## Architecture

- **Frontend (`/frontend`)**: React 19 + TypeScript + Vite + Tailwind CSS + TanStack Query.
- **Backend (`/backend`)**: Python + FastAPI + SQLAlchemy 2.0 + Pydantic v2 + Alembic migrations.
- **Database**: PostgreSQL 16 with ACID transactions, `SELECT ... FOR UPDATE` row locking on stock posting, an immutable `stock_movements` ledger, and Weighted Average Costing (WAC).
- **Tests (`/backend/tests`, `/e2e`)**: Pytest (unit + PostgreSQL integration) and Playwright end-to-end tests.

## Quickstart (Local Development)

1. Copy environment template:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL 16:
   ```bash
   docker compose up -d postgres
   ```
3. Run backend migrations and API server:
   ```bash
   cd backend
   python3 -m venv .venv && source .venv/bin/activate
   pip install -e ".[dev]"
   alembic upgrade head
   python -m app.seeds.bootstrap
   uvicorn app.main:app --reload --port 8000
   ```
4. Run frontend dev server:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

Open `http://localhost:5173` for the app and `http://localhost:8000/docs` for interactive OpenAPI documentation.
