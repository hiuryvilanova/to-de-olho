import asyncio
from src.core.database import AsyncSessionLocal
from src.pessoas.models import Pessoa
from src.coleta.tasks import coletar_noticias_pessoa
from src.noticias.models import Noticia
from src.mencoes.models import Mencao
from src.fontes.models import Fonte
from sqlalchemy import select

# Importar modelos
from src.auth.models import Usuario
from src.mencoes.models import Alerta
from src.organizacoes.models import Organizacao

async def run():
    async with AsyncSessionLocal() as session:
        # 1. Verificar se Galípolo já existe para não duplicar
        res = await session.execute(select(Pessoa).where(Pessoa.nome == "Gabriel Galípolo"))
        pessoa = res.scalar_one_or_none()
        
        if not pessoa:
            print("Criando perfil de Gabriel Galípolo...")
            pessoa = Pessoa(
                nome="Gabriel Galípolo",
                apelidos=["Galípolo"],
                cidade="Brasília",
                cargo="Diretor do Banco Central",
                empresa="Banco Central",
                palavras_chave=["Banco Central", "Copom", "juros"],
                twitter_handle="galipolo",
                instagram_handle="galipolo",
                youtube_handle="galipolo"
            )
            session.add(pessoa)
            await session.commit()
            await session.refresh(pessoa)
        
        print(f"Perfil: {pessoa.nome} (ID: {pessoa.id})")
        
        # 2. Rodar a coleta para o novo perfil
        print("\nDisparando pipeline de coleta (coletar_noticias_pessoa)...")
        stats = await coletar_noticias_pessoa(session, pessoa.id)
        await session.commit()
        print(f"Estatísticas da coleta: {stats}")
        
        # 3. Buscar as notícias recém-coletadas e verificar se a decodificação de URL funcionou
        print("\n--- NOTÍCIAS COLETADAS E DECODIFICADAS PARA GABRIEL GALÍPOLO ---")
        res_mencoes = await session.execute(
            select(Mencao, Noticia, Fonte.nome)
            .join(Noticia, Mencao.noticia_id == Noticia.id)
            .join(Fonte, Noticia.fonte_id == Fonte.id)
            .where(Mencao.pessoa_id == pessoa.id)
        )
        rows = res_mencoes.all()
        print(f"Total de notícias coletadas para Galípolo: {len(rows)}")
        
        for i, row in enumerate(rows):
            mencao, noticia, fonte_nome = row
            print(f"\n{i+1}. Título: {noticia.titulo}")
            print(f"   Fonte original: {fonte_nome} (Coletado por: {noticia.coletado_por})")
            print(f"   URL Salva no Banco: {noticia.url}")
            print(f"   Tema da IA: {mencao.tema_principal}")
            print(f"   Trecho Relevante: {mencao.trecho_relevante[:150]}...")

if __name__ == "__main__":
    asyncio.run(run())
