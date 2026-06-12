import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select
from src.core.database import AsyncSessionLocal
from src.coleta.models import TarefaColeta
from src.noticias.models import Noticia
from src.fontes.models import Fonte
from src.pessoas.models import Pessoa
from src.mencoes.models import Mencao

# Importar todos os modelos
from src.auth.models import Usuario
from src.mencoes.models import Alerta
from src.organizacoes.models import Organizacao

async def check():
    async with AsyncSessionLocal() as session:
        # 1. Listar as últimas 10 tarefas de coleta
        print("--- ÚLTIMAS 10 TAREFAS DE COLETA ---")
        res_tasks = await session.execute(
            select(TarefaColeta, Pessoa.nome)
            .join(Pessoa, TarefaColeta.pessoa_id == Pessoa.id)
            .order_by(TarefaColeta.criado_em.desc())
            .limit(10)
        )
        tasks = res_tasks.all()
        for t, pessoa_nome in tasks:
            print(f"Tarefa ID: {t.id} | Pessoa: {pessoa_nome} | Status: {t.status} | "
                  f"Tipo: {t.tipo} | Encontradas: {t.noticias_encontradas} | Novas: {t.noticias_novas} | "
                  f"Criada em: {t.criado_em} | Concluída em: {t.concluido_em} | Erro: {t.erro}")
        
        # 2. Listar notícias coletadas nas últimas 2 horas
        print("\n--- NOTÍCIAS COLETADAS NAS ÚLTIMAS 2 HORAS ---")
        two_hours_ago = datetime.utcnow() - timedelta(hours=2)
        res_noticias = await session.execute(
            select(Noticia, Fonte.nome)
            .join(Fonte, Noticia.fonte_id == Fonte.id)
            .where(Noticia.coletado_em >= two_hours_ago)
            .order_by(Noticia.coletado_em.desc())
        )
        noticias_recentes = res_noticias.all()
        print(f"Total de notícias coletadas recentemente: {len(noticias_recentes)}")
        for i, row in enumerate(noticias_recentes):
            noticia, fonte_nome = row
            print(f"\n{i+1}. Título: {noticia.titulo}")
            print(f"   Fonte: {fonte_nome} (Coletado por: {noticia.coletado_por})")
            print(f"   URL Salva: {noticia.url}")
            print(f"   Coletado em: {noticia.coletado_em}")

if __name__ == "__main__":
    asyncio.run(check())
