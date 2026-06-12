#!/bin/sh
set -e

echo "Aguardando PostgreSQL..."
until python -c "
import asyncio
from sqlalchemy import text
from src.core.database import AsyncSessionLocal

async def check():
    async with AsyncSessionLocal() as db:
        await db.execute(text('SELECT 1'))

asyncio.run(check())
" 2>/dev/null; do
  sleep 2
done

echo "Aplicando migrações Alembic..."
alembic upgrade head

echo "Iniciando aplicação..."
exec "$@"
