---
inclusion: always
---

# TenderForge — Configuration Steering

## The no-hardcoding policy

Nothing that should be dynamically configured, retrieved, calculated or persisted may be hardcoded into application logic. This is mandatory for:

- **Secrets** (JWT keys, API keys, DB passwords, OAuth/SMTP/cloud credentials) — environment variables or a secret manager only. No usable defaults, ever.
- **Application configuration** (DB URLs, CORS origins, storage locations, timeouts, retries, upload limits, pool settings, model identifiers, rate limits, feature flags) — central typed settings or YAML.
- **Business information** (companies, orgs, users, tenders, evidence, deadlines, financial records) — database or validated user input only. Demo fixtures must be explicitly isolated.
- **Operational policies** (bid evaluation weights, risk scoring, matching weights, notification preferences) — versioned YAML in `config/` or persisted policy records.
- **Frontend data** — authenticated API responses and persisted records. No fabricated production metrics.

## Central configuration architecture

```
Environment Variables / Secret Manager
            |
            v
Central Configuration Loader (backend/app/core/config.py, Pydantic-settings)
            |
            v
Typed Validation (schema, types, production guards)
            |
            v
Application Configuration (settings singleton + YAML policy cache)
            |
            v
Domain Services / Infrastructure
```

- `Settings` (Pydantic BaseSettings) validates env vars and `.env`.
- Nine YAML policy files in `config/` hold business policies (application, document_processing, bid_evaluation, financial_policies, risk_matrix, procurement_sources, opportunity_matching, monitoring_policies, market_intelligence).
- Typed accessor properties on `Settings` expose YAML values with documented fallbacks (e.g. `chunk_size_chars`, `allowed_extensions`).
- Organisation-specific settings persist in the database, not in code.

## Single authoritative source
Every configurable value has exactly one authoritative source. When introducing a value:
1. Name the single source (env var, YAML key, or DB column).
2. Define its type and validation rule.
3. Set an environment-appropriate value.
4. Document safe defaults; unsafe defaults are forbidden.
5. Define the failure policy (fail startup, fail request, or degrade explicitly).

Never duplicate a configurable value across modules. If two modules need the same value, both read from the single source.

## Environment separation
- `ENVIRONMENT` selects the profile: `development` | `test` | `staging` | `production`.
- Development/test may use SQLite, mock AI, ephemeral secrets, low bcrypt rounds.
- Production startup **fails** on: missing/weak JWT secret, `BCRYPT_ROUNDS < 12`, wildcard CORS, `AI_PROVIDER=mock`, default DB credentials.

## No silent mock fallback
- Mock providers and demo adapters exist only for explicitly configured development/test environments.
- Missing provider credentials produce actionable configuration errors (`AIConfigurationRequiredError`).
- Unknown connector types raise immediately (never silently degrade to mock).
- Synthetic data must never contaminate production records; demo seed scripts are opt-in only.

## Legitimate code constants
Immutable algorithmic/domain invariants may live in code when they have a single authoritative definition, documentation, test coverage, no cross-module duplication, and no environment/tenant variance. Examples: the magic-byte signature table, the RBAC role hierarchy, the response envelope field names.

## Review gate
Any PR that introduces a new configuration value must state: the value name, its source, its validation, its default (or why none), and its failure mode. PRs introducing hardcoded environment/tenant data or secret defaults are rejected.
