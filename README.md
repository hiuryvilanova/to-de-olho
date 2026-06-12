# Tô de Olho — Radar Reputacional

Plataforma de monitoramento reputacional (FastAPI + Next.js + PostgreSQL + Redis + Meilisearch + Celery).

## Stack

- **Backend:** FastAPI, SQLAlchemy, Alembic, Celery
- **Frontend:** Next.js 15
- **Infra local:** Docker Compose (Postgres, Redis, Meilisearch, workers)

## Desenvolvimento local

```bash
cp .env.example .env
docker compose up -d --build
```

- Frontend: http://localhost:3000
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

## Deploy em produção

### 1. GitHub

Repositório: https://github.com/hiuryvilanova/to-de-olho

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/hiuryvilanova/to-de-olho)

### URLs de produção

| Serviço | URL |
|---------|-----|
| **Frontend (Vercel)** | https://to-de-olho-alpha.vercel.app |
| **Backend (Render)** | https://todeolho-api.onrender.com *(após deploy do blueprint)* |
| **GitHub** | https://github.com/hiuryvilanova/to-de-olho |

### 2. Backend (Render)

1. Acesse [Render Blueprints](https://dashboard.render.com/blueprints)
2. **New Blueprint Instance** → conecte este repositório
3. Após o deploy, copie a URL da API (ex.: `https://todeolho-api.onrender.com`)
4. Em **Environment** do serviço `todeolho-api`, configure:
   - `FRONTEND_URL` = URL do Vercel
   - `CORS_ORIGINS` = mesma URL do frontend
5. Anote `BOOTSTRAP_ADMIN_PASSWORD` (gerado automaticamente) para o primeiro login em `admin@todeolho.app`

### 3. Frontend (Vercel)

1. Importe o repositório em [vercel.com/new](https://vercel.com/new)
2. **Root Directory:** `frontend`
3. Variável de ambiente: `NEXT_PUBLIC_API_URL` = URL da API Render
4. Deploy — produção: https://to-de-olho-alpha.vercel.app

### CI

GitHub Actions roda testes backend e build frontend em cada push para `main`.
