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
        # 1. Tarefas criadas nos últimos 10 minutos
        ten_minutes_ago = datetime.utcnow() - timedelta(minutes=10)
        res_tasks = await session.execute(
            select(TarefaColeta, Pessoa.nome)
            .join(Pessoa, TarefaColeta.pessoa_id == Pessoa.id)
            .where(TarefaColeta.criado_em >= ten_minutes_ago)
            .order_by(TarefaColeta.criado_em.desc())
        )
        tasks = res_tasks.all()
        print(f"Total de tarefas nos últimos 10 minutos: {len(tasks)}")
        for t, pessoa_nome in tasks:
            print(f"Tarefa ID: {t.id} | Pessoa: {pessoa_nome} | Status: {t.status} | "
                  f"Tipo: {t.tipo} | Encontradas: {t.noticias_encontradas} | Novas: {t.noticias_novas} | "
                  f"Criada em: {t.criado_em} | Concluída em: {t.concluido_em} | Erro: {t.erro}")
        
        # 2. Notícias criadas nos últimos 10 minutos
        res_noticias = await session.execute(
            select(Noticia, Fonte.nome, Mencao)
            .join(Fonte, Noticia.fonte_id == Fonte.id)
            .join(Mencao, Mencao.noticia_id == Noticia.id)
            .where(Noticia.coletado_em >= ten_minutes_ago)
            .order_by(Noticia.coletado_em.desc())
        )
        noticias = res_noticias.all()
        print(f"\nTotal de notícias criadas nos últimos 10 minutos: {len(noticias)}")
        for i, row in enumerate(noticias):
            noticia, fonte_nome, mencao = row
            print(f"\n{i+1}. Título: {noticia.titulo}")
            print(f"   Fonte: {fonte_nome} (Coletado por: {noticia.coletado_por})")
            print(f"   URL Salva: {noticia.url}")
            print(f"   Tema: {mencao.tema_principal} | Risco: {mencao.risco}")
            print(f"   Trecho Relevante: {mencao.trecho_relevante[:150]}...")

if __name__ == "__main__":
    asyncio.run(check())
