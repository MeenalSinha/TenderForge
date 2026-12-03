# Kiro Setup Guide

## Prerequisites
- Kiro IDE installed (this project uses Kiro IDE client).
- Repository cloned to your local machine.
- Python 3.11+ and Node 18+ on your PATH.

## First-time setup

```powershell
# 1. Clone and enter the project
cd TenderForge-1

# 2. Install backend dependencies
pip install -r backend/requirements.txt

# 3. Install frontend dependencies
cd frontend && npm ci && cd ..

# 4. Copy the environment template
copy .env.example .env
# Edit .env — set at minimum:
#   JWT_SECRET_KEY=<run: python -c "import secrets; print(secrets.token_urlsafe(48))">
#   DATABASE_URL=sqlite:///./tenderforge.db  (dev default)
#   AI_PROVIDER=mock  (dev default)

# 5. Verify backend
python -m pytest tests -q

# 6. Verify frontend build
cd frontend && npm run build && cd ..
```

## Opening in Kiro IDE
1. Open the `TenderForge-1` folder in Kiro IDE.
2. Kiro automatically loads all steering documents from `.kiro/steering/`.
3. All six hooks activate at session start.
4. Custom agents appear in the agent picker (bottom of the chat pane).

## Using custom agents
- Switch agents via the agent picker (click the agent name in the chat bar).
- For architectural questions: select **architecture-auditor**.
- For backend feature work: select **backend-engineer**.
- For frontend work: select **frontend-engineer**.
- For security review: select **security-auditor**.
- For test writing or suite verification: select **qa-engineer**.

## Running specs
Specs for Phase 2 and Phase 3 work live in `.kiro/specs/`. Open a spec directory and use the Kiro Specs panel to review requirements, design, and run tasks.

## Development environment (non-Docker)
```powershell
# Terminal 1 — backend
uvicorn backend.app.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend && npm run dev
# App at http://localhost:3000
```

## Production environment (Docker)
```powershell
# Requires .env with POSTGRES_PASSWORD, JWT_SECRET_KEY, BCRYPT_ROUNDS=12,
# and a real AI_PROVIDER (or AI_PROVIDER=none)
docker compose up --build
# App at http://localhost
```
