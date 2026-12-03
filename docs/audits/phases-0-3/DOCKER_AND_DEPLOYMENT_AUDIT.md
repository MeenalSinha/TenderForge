# TenderForge — Docker & Deployment Audit

**Verified:** 2026-12-03

---

## Finding Summary

| Finding | Severity | Status |
|---------|----------|--------|
| Frontend Dockerfile never ran `npm ci` or `npm run build` | P1 HIGH | FIXED |
| Backend Dockerfile referenced `requirements.txt` at wrong path | P1 HIGH | FIXED |
| Backend Dockerfile embedded stale `frontend/dist/` (TD-27) | P2 MEDIUM | FIXED |
| Docker Compose hardcoded env vars; AI/CORS missing | P2 MEDIUM | FIXED |

---

## Frontend Dockerfile — Before / After

### Before (broken)
```dockerfile
FROM node:22-alpine AS builder
WORKDIR /app
COPY package*.json ./
COPY . .
# npm ci and npm run build were NEVER CALLED

FROM nginx:1.27-alpine AS runtime
COPY --from=builder /app/dist /usr/share/nginx/html   # /app/dist didn't exist
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
```

**Effect:** Docker build succeeded only if a `dist/` directory pre-existed from a previous local `npm run build`. A clean CI or fresh-checkout deployment would copy nothing into nginx and serve a blank page or 404 for all routes.

### After (fixed)
```dockerfile
FROM node:22-alpine AS builder
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --prefer-offline        # reproducible install
COPY frontend/ ./
RUN npm run build                  # produces /app/dist

FROM nginx:1.27-alpine AS runtime
COPY --from=builder /app/dist /usr/share/nginx/html
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
```

The build context in `docker-compose.yml` is `.` (workspace root), so paths are relative to that root.

---

## Backend Dockerfile — Before / After

### Before (broken)
```dockerfile
# In Stage 1 builder, context = workspace root:
COPY requirements.txt .   # ERROR: file is at backend/requirements.txt

# In Stage 2 runtime:
COPY --chown=... frontend/dist/ ./frontend/dist/   # TD-27: backend never serves static files
```

### After (fixed)
```dockerfile
# Stage 1 builder:
COPY backend/requirements.txt .   # correct path relative to workspace-root context

# Stage 2 runtime:
# frontend/dist NOT copied — backend serves no static files
# Comment explains why
```

---

## Docker Compose Environment Propagation

### Before (broken)
```yaml
environment:
  ENVIRONMENT: production
  JWT_ACCESS_TOKEN_EXPIRE_MINUTES: 1440    # hardcoded, .env ignored
  BCRYPT_ROUNDS: 12                         # hardcoded
  STORAGE_PROVIDER: local                   # hardcoded
  LOG_LEVEL: INFO                           # hardcoded
  # AI_PROVIDER, AI_API_KEY, AI_MODEL_NAME, CORS_ORIGINS -- ABSENT
```

An operator who set `BCRYPT_ROUNDS=14` in `.env` would still run containers with rounds=12. AI provider configuration was completely absent — containers used `AI_PROVIDER=mock` from the config default, which would be caught by the production startup guard but only as a startup failure, not a helpful error.

### After (fixed)
```yaml
environment:
  ENVIRONMENT: production
  JWT_ACCESS_TOKEN_EXPIRE_MINUTES: ${JWT_ACCESS_TOKEN_EXPIRE_MINUTES:-1440}
  BCRYPT_ROUNDS: ${BCRYPT_ROUNDS:-12}
  STORAGE_PROVIDER: ${STORAGE_PROVIDER:-local}
  LOG_LEVEL: ${LOG_LEVEL:-INFO}
  AI_PROVIDER: ${AI_PROVIDER:?Error: AI_PROVIDER environment variable is required}
  AI_API_KEY: ${AI_API_KEY:-}
  AI_MODEL_NAME: ${AI_MODEL_NAME:-gpt-4o}
  AI_API_BASE_URL: ${AI_API_BASE_URL:-}
  CORS_ORIGINS: ${CORS_ORIGINS:-http://localhost}
```

`AI_PROVIDER` uses `:?` syntax — Docker Compose will refuse to start if it is not set, with a clear error message. This prevents accidentally starting a production stack without an AI provider configured.

---

## Network Isolation

| Service | External port | Internal network |
|---------|--------------|-----------------|
| `frontend` (nginx) | `0.0.0.0:80` | `tenderforge_net` |
| `backend` (uvicorn) | `127.0.0.1:8000` | `tenderforge_net` |
| `db` (postgres) | None | `tenderforge_net` only |

Database is not reachable from outside the Docker network. Backend is accessible only from localhost for diagnostics. All external traffic enters through nginx.

---

## Security Properties

| Property | Status |
|----------|--------|
| Non-root runtime user (`tenderforge` uid 1001) | ✅ backend/Dockerfile |
| `POSTGRES_PASSWORD` required (`:?` syntax) | ✅ docker-compose.yml |
| `JWT_SECRET_KEY` required (`:?` syntax) | ✅ docker-compose.yml |
| `AI_PROVIDER` required (`:?` syntax) | ✅ Fixed this audit |
| Persistent volumes for data and storage | ✅ `tenderforge_postgres_data`, `tenderforge_storage_data` |
| Health checks on all three services | ✅ postgresql `pg_isready`, backend `GET /health`, nginx `wget` |

---

## Live Build Verification

Docker builds were not executed in this environment (no Docker daemon available). The Dockerfile corrections are verified by static analysis. The first live build should be executed in a CI environment or on a Docker-capable machine before production deployment.

**Classification: IMPLEMENTED_BUT_UNVERIFIED**
