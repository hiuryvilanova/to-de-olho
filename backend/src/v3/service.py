"""
Radar Reputacional — V3 Intelligence Service
"""

from collections import defaultdict

from sqlalchemy import case, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.fontes.models import Fonte
from src.mencoes.models import Mencao
from src.noticias.models import Noticia
from src.pessoas.models import Pessoa
from src.pessoas.service import calculate_ierp


async def get_grafo_conexoes(
    db: AsyncSession,
    pessoa_ids: list[int] | None = None,
    limit: int = 200,
) -> dict:
    if pessoa_ids is not None and not pessoa_ids:
        return {"nodes": [], "edges": [], "stats": {"total_nodes": 0, "total_edges": 0, "mentions_analyzed": 0}}

    query = (
        select(
            Mencao.id,
            Mencao.tema_principal,
            Mencao.sentimento,
            Pessoa.id.label("pessoa_id"),
            Pessoa.nome.label("pessoa_nome"),
            Noticia.id.label("noticia_id"),
            Noticia.titulo.label("noticia_titulo"),
            Fonte.id.label("fonte_id"),
            Fonte.nome.label("fonte_nome"),
        )
        .join(Pessoa, Pessoa.id == Mencao.pessoa_id)
        .join(Noticia, Noticia.id == Mencao.noticia_id)
        .outerjoin(Fonte, Fonte.id == Noticia.fonte_id)
        .order_by(Mencao.criado_em.desc())
        .limit(limit)
    )
    if pessoa_ids:
        query = query.where(Mencao.pessoa_id.in_(pessoa_ids))

    rows = (await db.execute(query)).all()

    nodes: dict[str, dict] = {}
    edge_seen: set[str] = set()
    edges: list[dict] = []

    def add_node(node_id: str, label: str, tipo: str):
        nodes[node_id] = {"id": node_id, "label": label, "tipo": tipo}

    def add_edge(source: str, target: str, relacao: str, weight: float = 1.0):
        key = f"{source}|{target}|{relacao}"
        if key in edge_seen:
            return
        edge_seen.add(key)
        edges.append(
            {
                "source": source,
                "target": target,
                "relacao": relacao,
                "weight": weight,
            }
        )

    for row in rows:
        pessoa_node = f"pessoa:{row.pessoa_id}"
        noticia_node = f"noticia:{row.noticia_id}"
        add_node(pessoa_node, row.pessoa_nome, "pessoa")
        add_node(noticia_node, row.noticia_titulo[:90], "noticia")
        add_edge(pessoa_node, noticia_node, "menciona")

        if row.fonte_id:
            fonte_node = f"fonte:{row.fonte_id}"
            add_node(fonte_node, row.fonte_nome, "fonte")
            add_edge(noticia_node, fonte_node, "publicada_em")

        if row.tema_principal:
            tema_node = f"tema:{row.tema_principal.lower()}"
            add_node(tema_node, row.tema_principal, "tema")
            add_edge(noticia_node, tema_node, "aborda_tema")
            add_edge(pessoa_node, tema_node, f"associada_{row.sentimento or 'neutro'}")

    return {
        "nodes": list(nodes.values()),
        "edges": edges,
        "stats": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "mentions_analyzed": len(rows),
        },
    }


async def comparar_pessoas_v3(db: AsyncSession, pessoa_ids: list[int]) -> dict:
    if not pessoa_ids:
        return {"items": []}

    pessoas = (
        await db.execute(select(Pessoa).where(Pessoa.id.in_(pessoa_ids)))
    ).scalars().all()

    items = []
    for pessoa in pessoas:
        metrics_row = (
            await db.execute(
                select(
                    func.count(Mencao.id).label("total"),
                    func.sum(case((Mencao.sentimento == "positivo", 1), else_=0)).label("positivas"),
                    func.sum(case((Mencao.sentimento == "negativo", 1), else_=0)).label("negativas"),
                    func.sum(case((Mencao.sentimento == "neutro", 1), else_=0)).label("neutras"),
                    func.sum(case((Mencao.sentimento == "misto", 1), else_=0)).label("mistas"),
                    func.sum(case((Mencao.risco == "alto", 1), else_=0)).label("alto_risco"),
                    func.count(distinct(Noticia.fonte_id)).label("fontes_distintas"),
                )
                .outerjoin(Noticia, Noticia.id == Mencao.noticia_id)
                .where(Mencao.pessoa_id == pessoa.id)
            )
        ).one()

        total = int(metrics_row.total or 0)
        positivas = int(metrics_row.positivas or 0)
        negativas = int(metrics_row.negativas or 0)
        neutras = int(metrics_row.neutras or 0)
        mistas = int(metrics_row.mistas or 0)
        alto_risco = int(metrics_row.alto_risco or 0)
        fontes_distintas = int(metrics_row.fontes_distintas or 0)

        score = calculate_ierp(positivas, negativas, neutras, mistas)
        risco_geral = "alto" if alto_risco >= 3 else "medio" if alto_risco >= 1 else "baixo"

        items.append(
            {
                "pessoa_id": pessoa.id,
                "nome": pessoa.nome,
                "cargo": pessoa.cargo,
                "cidade": pessoa.cidade,
                "total_mencoes": total,
                "positivas": positivas,
                "negativas": negativas,
                "neutras": neutras,
                "mistas": mistas,
                "fontes_distintas": fontes_distintas,
                "alto_risco": alto_risco,
                "score_ierp": score,
                "risco_geral": risco_geral,
            }
        )

    items.sort(key=lambda x: x["score_ierp"], reverse=True)
    for idx, item in enumerate(items, start=1):
        item["ranking"] = idx

    return {"items": items}


async def mapa_narrativas_v3(
    db: AsyncSession,
    pessoa_id: int | None = None,
    limit: int = 12,
    pessoa_ids: list[int] | None = None,
) -> dict:
    query = (
        select(
            Mencao.tema_principal,
            Mencao.sentimento,
            Fonte.nome,
            func.count(Mencao.id).label("cnt"),
        )
        .join(Noticia, Noticia.id == Mencao.noticia_id)
        .outerjoin(Fonte, Fonte.id == Noticia.fonte_id)
        .where(Mencao.tema_principal.isnot(None))
        .group_by(Mencao.tema_principal, Mencao.sentimento, Fonte.nome)
        .order_by(func.count(Mencao.id).desc())
        .limit(limit * 3)
    )
    if pessoa_id is not None:
        query = query.where(Mencao.pessoa_id == pessoa_id)
    elif pessoa_ids is not None:
        if not pessoa_ids:
            return {"items": []}
        query = query.where(Mencao.pessoa_id.in_(pessoa_ids))

    rows = (await db.execute(query)).all()

    temas = defaultdict(lambda: {"total": 0, "polaridade": defaultdict(int), "fontes": defaultdict(int)})
    for tema, sentimento, fonte_nome, count in rows:
        t = temas[tema]
        t["total"] += int(count)
        t["polaridade"][sentimento or "neutro"] += int(count)
        t["fontes"][fonte_nome or "Desconhecida"] += int(count)

    items = []
    for tema, data in temas.items():
        polaridade = dict(data["polaridade"])
        fontes = sorted(data["fontes"].items(), key=lambda x: x[1], reverse=True)[:3]
        items.append(
            {
                "tema": tema,
                "total_mencoes": data["total"],
                "polaridade": polaridade,
                "top_fontes": [{"nome": n, "count": c} for n, c in fontes],
            }
        )

    items.sort(key=lambda x: x["total_mencoes"], reverse=True)
    return {"items": items[:limit]}
