# Deploying TenderForge on Render + Neon (Free Tier)

This guide deploys TenderForge as a single **Render Free Web Service** (FastAPI API + built React SPA) backed by a **Neon Free Serverless PostgreSQL** database.

## 1. Create a Free Neon PostgreSQL Database
1. Sign in at https://neon.tech and create a new project (Free Tier).
2. Copy your **Connection String** (ensure `?sslmode=require` is included, e.g. `postgresql://neondb_owner:<password>@<endpoint>.aws.neon.tech/neondb?sslmode=require`).

## 2. Deploy via Render Blueprint (`render.yaml`)
1. Push your repository to GitHub (`main`).
2. Sign in at https://render.com -> **New +** -> **Blueprint**.
3. Connect your `TenderForge` GitHub repository. Render will automatically detect `render.yaml`.
4. When prompted for environment variables:
   - **`DATABASE_URL`**: Paste your Neon PostgreSQL connection string (`postgresql://...?sslmode=require`).
   - **`AI_API_KEY`** (optional): Leave blank if using `AI_PROVIDER=none`, or set `AI_PROVIDER=openai` (or `gemini`/`anthropic`) and provide your API key.
   - `JWT_SECRET_KEY` is generated automatically by Render (`generateValue: true`).
   - `RENDER_EXTERNAL_URL` is injected automatically by Render and added to `CORS_ORIGINS` at startup.
5. Click **Apply** to build and start the service.

## 3. Verify Deployment
- Open `https://<your-service>.onrender.com/health` -> expects `{"status":"healthy",...}`.
- Open `https://<your-service>.onrender.com/` -> loads TenderForge UI.
- Register your first Admin organization account on the sign-in screen.

## Free-Tier Notes
- **Cold starts:** Render Free Web Services spin down after 15 minutes of inactivity; Neon Free computes auto-suspend when idle (`pool_pre_ping=True` is enabled in `session.py` to reconnect cleanly).
- **Ephemeral disk:** Render Free tier local `./storage` is ephemeral across redeploys/restarts.
