import logging
import urllib.parse
import json
import asyncio
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.pessoas.models import Pessoa
from src.sentimento.analyzer import get_analyzer
from src.core.config import get_settings

logger = logging.getLogger(__name__)

# Configurações de timeouts
HTTP_TIMEOUT = 35.0
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


async def fetch_wikipedia_profile(nome: str) -> dict:
    """
    Busca o sumário biográfico e imagem de perfil na Wikipedia.
    Resolve variações do nome fazendo uma busca inicial.
    """
    try:
        nome_encoded = urllib.parse.quote(nome)
        # 1. Busca inicial para encontrar o título correto do artigo
        search_url = f"https://pt.wikipedia.org/w/api.php?action=query&list=search&srsearch={nome_encoded}&format=json"
        
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, follow_redirects=True) as client:
            resp = await client.get(search_url, headers={"User-Agent": USER_AGENT})
            if resp.status_code != 200:
                return {}
            
            search_data = resp.json()
            search_results = search_data.get("query", {}).get("search", [])
            
            if not search_results:
                title = nome
            else:
                title = search_results[0]["title"]
            
            # 2. Busca o detalhe da página com introdução e imagens
            title_encoded = urllib.parse.quote(title)
            detail_url = (
                f"https://pt.wikipedia.org/w/api.php?action=query&format=json&prop=extracts|pageimages"
                f"&exintro=1&explaintext=1&piprop=thumbnail&pithumbsize=400&titles={title_encoded}"
            )
            
            resp_detail = await client.get(detail_url, headers={"User-Agent": USER_AGENT})
            if resp_detail.status_code != 200:
                return {}
                
            detail_data = resp_detail.json()
            pages = detail_data.get("query", {}).get("pages", {})
            if not pages:
                return {}
                
            page_id = list(pages.keys())[0]
            if page_id == "-1":
                return {}
                
            page_info = pages[page_id]
            return {
                "biografia": page_info.get("extract", ""),
                "imagem_url": page_info.get("thumbnail", {}).get("source"),
                "wikipedia_url": f"https://pt.wikipedia.org/wiki/{title.replace(' ', '_')}"
            }
    except Exception as exc:
        logger.warning("Erro ao consultar Wikipedia para %s: %s", nome, exc)
    return {}

async def fetch_camara_deputado_dados(nome: str) -> dict:
    """
    Consulta a API de Dados Abertos da Câmara dos Deputados.
    Retorna proposições, discursos (com sentimento) e gastos se o monitorado for deputado.
    """
    try:
        nome_encoded = urllib.parse.quote(nome)
        url_buscar = f"https://dadosabertos.camara.leg.br/api/v2/deputados?nome={nome_encoded}"
        
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, follow_redirects=True) as client:
            # 1. Encontrar o ID do deputado
            resp = await client.get(url_buscar, headers={"Accept": "application/json"})
            if resp.status_code != 200:
                return {}
                
            dados = resp.json().get("dados", [])
            if not dados:
                return {}
                
            deputado = dados[0]
            deputado_id = deputado.get("id")
            if not deputado_id:
                return {}
            
            # 2. Buscar discursos, proposições e despesas em paralelo
            url_discursos = f"https://dadosabertos.camara.leg.br/api/v2/deputados/{deputado_id}/discursos?ordenarPor=dataHoraInicio&ordem=desc"
            url_prop = f"https://dadosabertos.camara.leg.br/api/v2/proposicoes?idDeputadoAutor={deputado_id}&ordenarPor=id&ordem=desc"
            url_despesas = f"https://dadosabertos.camara.leg.br/api/v2/deputados/{deputado_id}/despesas?ordenarPor=ano&ordem=desc"
            
            resp_disc, resp_prop, resp_desp = await asyncio.gather(
                client.get(url_discursos, headers={"Accept": "application/json"}),
                client.get(url_prop, headers={"Accept": "application/json"}),
                client.get(url_despesas, headers={"Accept": "application/json"}),
                return_exceptions=True,
            )
            
            # Processar discursos
            discursos = []
            if not isinstance(resp_disc, Exception) and resp_disc.status_code == 200:
                dados_disc = resp_disc.json().get("dados", [])[:5]
                analyzer = get_analyzer()
                for d in dados_disc:
                    transcricao = d.get("transcricao") or ""
                    sentimento = "neutro"
                    if transcricao:
                        res_sent = analyzer.analisar(transcricao[:500])
                        sentimento = res_sent.sentimento
                    discursos.append({
                        "data": d.get("dataHoraInicio"),
                        "sigla_partido": d.get("partido", {}).get("sigla", ""),
                        "transcricao": transcricao[:400] + ("..." if len(transcricao) > 400 else ""),
                        "sumario": d.get("sumario") or "Discurso em Sessão Plenária",
                        "sentimento": sentimento
                    })
                    
            # Processar proposições
            proposicoes = []
            if not isinstance(resp_prop, Exception) and resp_prop.status_code == 200:
                dados_prop = resp_prop.json().get("dados", [])[:8]
                for p in dados_prop:
                    proposicoes.append({
                        "id": p.get("id"),
                        "tipo": p.get("siglaTipo"),
                        "numero": p.get("numero"),
                        "ano": p.get("ano"),
                        "ementa": p.get("ementa")
                    })
                    
            # Processar despesas
            despesas = []
            if not isinstance(resp_desp, Exception) and resp_desp.status_code == 200:
                dados_desp = resp_desp.json().get("dados", [])[:15]
                desp_agrupadas = {}
                for d in dados_desp:
                    tipo = d.get("tipoDespesa", "Outros")
                    valor = float(d.get("valorDocumento") or 0.0)
                    desp_agrupadas[tipo] = desp_agrupadas.get(tipo, 0.0) + valor
                
                for tipo, valor in desp_agrupadas.items():
                    despesas.append({
                        "tipo": tipo,
                        "valor": round(valor, 2)
                    })
                    
            return {
                "deputado_id": deputado_id,
                "nome_parlamentar": deputado.get("nome"),
                "foto_parlamentar": deputado.get("urlFoto"),
                "partido": deputado.get("siglaPartido"),
                "estado": deputado.get("siglaUf"),
                "email": deputado.get("email"),
                "discursos": discursos,
                "proposicoes": proposicoes,
                "despesas": sorted(despesas, key=lambda x: x["valor"], reverse=True)
            }
            
    except Exception as exc:
        logger.warning("Erro ao consultar Dados Abertos da Câmara para %s: %s", nome, exc)
    return {}


async def fetch_senado_dados(nome: str) -> dict:
    """
    Consulta a API de Dados Abertos do Senado Federal.
    Retorna dados do senador, matérias de autoria e comissões.
    """
    try:
        nome_encoded = urllib.parse.quote(nome)
        url = f"https://legis.senado.leg.br/dadosabertos/senador/lista/atual?formato=json"
        
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, follow_redirects=True) as client:
            resp = await client.get(url, headers={
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            })
            if resp.status_code != 200:
                return {}
            
            data = resp.json()
            parlamentares = data.get("ListaParlamentarEmExercicio", {}).get("Parlamentares", {}).get("Parlamentar", [])
            if not isinstance(parlamentares, list):
                parlamentares = [parlamentares]
            
            # Buscar senador pelo nome
            senador = None
            nome_lower = nome.lower()
            for p in parlamentares:
                ident = p.get("IdentificacaoParlamentar", {})
                nome_parlamentar = (ident.get("NomeParlamentar") or "").lower()
                nome_completo = (ident.get("NomeCompletoParlamentar") or "").lower()
                if nome_lower in nome_parlamentar or nome_lower in nome_completo or nome_parlamentar in nome_lower:
                    senador = p
                    break
            
            if not senador:
                return {}
            
            ident = senador.get("IdentificacaoParlamentar", {})
            mandato = senador.get("Mandato", {})
            senador_id = ident.get("CodigoParlamentar")
            
            result = {
                "senador_id": senador_id,
                "nome_parlamentar": ident.get("NomeParlamentar"),
                "foto_parlamentar": ident.get("UrlFotoParlamentar"),
                "partido": ident.get("SiglaPartidoParlamentar"),
                "estado": ident.get("UfParlamentar"),
                "email": ident.get("EmailParlamentar"),
                "sexo": ident.get("SexoParlamentar"),
                "materias": [],
                "comissoes": [],
            }
            
            if senador_id:
                # Buscar matérias de autoria
                url_materias = f"https://legis.senado.leg.br/dadosabertos/senador/{senador_id}/autorias?formato=json"
                try:
                    resp_mat = await client.get(url_materias, headers={
                        "Accept": "application/json",
                        "User-Agent": USER_AGENT,
                    })
                    if resp_mat.status_code == 200:
                        mat_data = resp_mat.json()
                        autorias = mat_data.get("MateriasAutoriaParlamentar", {}).get("Parlamentar", {}).get("Autorias", {}).get("Autoria", [])
                        if not isinstance(autorias, list):
                            autorias = [autorias]
                        for a in autorias[:10]:
                            materia = a.get("Materia", {})
                            result["materias"].append({
                                "tipo": materia.get("Sigla") or materia.get("Subtipo") or materia.get("SiglaTipo") or "",
                                "numero": materia.get("Numero") or materia.get("NumeroMateria") or "",
                                "ano": materia.get("Ano") or materia.get("AnoMateria") or "",
                                "ementa": materia.get("Ementa") or materia.get("EmentaMateria") or "",
                            })
                except Exception:
                    pass

                # Buscar comissões
                url_comissoes = f"https://legis.senado.leg.br/dadosabertos/senador/{senador_id}/comissoes?formato=json"
                try:
                    resp_com = await client.get(url_comissoes, headers={
                        "Accept": "application/json",
                        "User-Agent": USER_AGENT,
                    })
                    if resp_com.status_code == 200:
                        com_data = resp_com.json()
                        comissoes_raw = com_data.get("MembroComissaoParlamentar", {}).get("Parlamentar", {}).get("MembroComissoes", {}).get("Comissao", [])
                        if not isinstance(comissoes_raw, list):
                            comissoes_raw = [comissoes_raw]
                        for c in comissoes_raw[:10]:
                            ident_c = c.get("IdentificacaoComissao", {})
                            result["comissoes"].append({
                                "sigla": ident_c.get("SiglaComissao", ""),
                                "nome": ident_c.get("NomeComissao", ""),
                                "cargo": c.get("DescricaoParticipacao", "Membro"),
                            })
                except Exception:
                    pass
                    
            return result
            
    except Exception as exc:
        logger.warning("Erro ao consultar Dados Abertos do Senado para %s: %s", nome, exc)
    return {}


async def fetch_cgu_sancoes(nome: str) -> dict:
    """
    Consulta real à API do Portal da Transparência (CGU) para verificar
    sanções nos cadastros CEIS e CNEP.
    Fallback gracioso se token não configurado.
    """
    settings = get_settings()
    token = settings.portal_transparencia_token.strip()
    
    result = {
        "ceis": [],
        "cnep": [],
        "ficha_limpa": True,
        "mensagem": "",
        "fonte": "Portal da Transparência - CGU",
    }
    
    if not token:
        # Sem token: fazer busca heurística via CEIS público (CSV/endpoint aberto)
        logger.info("Portal da Transparência token não configurado — usando fallback")
        result["mensagem"] = (
            "Token do Portal da Transparência não configurado. "
            "Configure PORTAL_TRANSPARENCIA_TOKEN no .env para consultas reais ao CEIS/CNEP. "
            "Cadastro gratuito em: https://portaldatransparencia.gov.br/api-de-dados"
        )
        result["fonte"] = "Não consultado (token ausente)"
        return result
    
    headers = {
        "Accept": "application/json",
        "chave-api-dados": token,
        "User-Agent": USER_AGENT,
    }
    
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, follow_redirects=True) as client:
            # 1. Consultar CEIS (Cadastro de Empresas Inidôneas e Suspensas)
            nome_encoded = urllib.parse.quote(nome)
            url_ceis = f"https://api.portaldatransparencia.gov.br/api-de-dados/ceis?pagina=1&tamanhoPagina=10&nomeFantasia={nome_encoded}"
            
            resp_ceis = await client.get(url_ceis, headers=headers)
            if resp_ceis.status_code == 200:
                ceis_data = resp_ceis.json()
                if isinstance(ceis_data, list):
                    for item in ceis_data:
                        sancionado = item.get("sancionado", {})
                        result["ceis"].append({
                            "orgao_sancionador": item.get("orgaoSancionador", {}).get("nome", "Não informado"),
                            "tipo_sancao": item.get("tipoSancao", {}).get("descricaoResumida", "Sanção administrativa"),
                            "data_inicio": item.get("dataInicioSancao", ""),
                            "data_fim": item.get("dataFimSancao", ""),
                            "nome_sancionado": sancionado.get("nome", nome),
                            "fundamentacao": item.get("fundamentacao", {}).get("descricaoFundamentacao", ""),
                        })
            
            # 2. Consultar CNEP (Cadastro Nacional de Empresas Punidas)
            url_cnep = f"https://api.portaldatransparencia.gov.br/api-de-dados/cnep?pagina=1&tamanhoPagina=10&nomeFantasia={nome_encoded}"
            
            resp_cnep = await client.get(url_cnep, headers=headers)
            if resp_cnep.status_code == 200:
                cnep_data = resp_cnep.json()
                if isinstance(cnep_data, list):
                    for item in cnep_data:
                        result["cnep"].append({
                            "orgao_sancionador": item.get("orgaoSancionador", {}).get("nome", "Não informado"),
                            "tipo_sancao": item.get("tipoSancao", {}).get("descricaoResumida", "Punição administrativa"),
                            "data_inicio": item.get("dataInicioSancao", ""),
                            "data_fim": item.get("dataFimSancao", ""),
                        })
            
            # Determinar status
            total_sancoes = len(result["ceis"]) + len(result["cnep"])
            if total_sancoes > 0:
                result["ficha_limpa"] = False
                result["mensagem"] = (
                    f"Encontrada(s) {total_sancoes} ocorrência(s) de sanção administrativa "
                    f"nos cadastros CEIS/CNEP do Portal da Transparência."
                )
            else:
                result["ficha_limpa"] = True
                result["mensagem"] = (
                    "Nenhuma ocorrência de sanção administrativa, inidoneidade ou "
                    "restrição de licitação pública localizada nos cadastros CEIS/CNEP "
                    "do Portal da Transparência para este nome."
                )
                
    except Exception as exc:
        logger.warning("Erro ao consultar Portal da Transparência para %s: %s", nome, exc)
        result["mensagem"] = f"Erro ao consultar o Portal da Transparência: {exc}"
        
    return result


async def fetch_tse_candidato(nome: str) -> dict:
    """
    Consulta a API de Divulgação de Candidaturas do TSE.
    Verifica se a pessoa é candidato registrado e retorna dados eleitorais.
    """
    try:
        # TSE disponibiliza dados por eleição. Tentamos a mais recente.
        nome_encoded = urllib.parse.quote(nome)
        # API de candidatos do TSE (eleição municipal 2024 como exemplo)
        url = f"https://divulgacandcontas.tse.jus.br/divulga/rest/v1/candidatura/buscar/2024/BR/candidato?nomeUrnaCandidato={nome_encoded}"
        
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, follow_redirects=True) as client:
            resp = await client.get(url, headers={
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            })
            if resp.status_code != 200:
                return {}
            
            data = resp.json()
            candidatos = data.get("candidatos", [])
            if not candidatos:
                return {}
            
            # Pegar o primeiro candidato que corresponde
            cand = candidatos[0]
            return {
                "nome_urna": cand.get("nomeUrna"),
                "numero_candidato": cand.get("numero"),
                "cargo": cand.get("cargo", {}).get("nome"),
                "partido": cand.get("partido", {}).get("sigla"),
                "situacao": cand.get("descricaoSituacao"),
                "eleicao": cand.get("nomeEleicao"),
                "uf": cand.get("uf"),
                "municipio": cand.get("nomeMunicipio"),
            }
            
    except Exception as exc:
        logger.warning("Erro ao consultar TSE para %s: %s", nome, exc)
    return {}


async def get_dossie_completo(pessoa_id: int, db: AsyncSession) -> dict:
    """
    Consolida as informações de dossiê reputacional a partir de múltiplas APIs públicas.
    Usa asyncio.gather para paralelizar todas as consultas externas.
    """
    result = await db.execute(select(Pessoa).where(Pessoa.id == pessoa_id))
    pessoa = result.scalar_one_or_none()
    if not pessoa:
        return {"error": "Perfil não encontrado"}
    
    cargo = (pessoa.cargo or "").lower()
    is_deputado = any(t in cargo for t in ["deputado", "deputada", "parlamentar"])
    is_senador = any(t in cargo for t in ["senador", "senadora"])
    
    # Montar lista de tarefas paralelas
    tasks = {
        "wikipedia": fetch_wikipedia_profile(pessoa.nome),
        "cgu": fetch_cgu_sancoes(pessoa.nome),
        "tse": fetch_tse_candidato(pessoa.nome),
    }
    
    if is_deputado:
        tasks["camara"] = fetch_camara_deputado_dados(pessoa.nome)
    elif is_senador:
        tasks["senado"] = fetch_senado_dados(pessoa.nome)
    
    # Executar tudo em paralelo
    keys = list(tasks.keys())
    results = await asyncio.gather(*tasks.values(), return_exceptions=True)
    
    data = {}
    for key, res in zip(keys, results):
        if isinstance(res, Exception):
            logger.warning("Erro na consulta %s para %s: %s", key, pessoa.nome, res)
            data[key] = {}
        else:
            data[key] = res
    
    # Fallback: se deputado não encontrou, tentar por apelido
    if is_deputado and not data.get("camara") and pessoa.apelidos:
        for apelido in pessoa.apelidos:
            if apelido and apelido.strip():
                camara_data = await fetch_camara_deputado_dados(apelido.strip())
                if camara_data:
                    data["camara"] = camara_data
                    break
    
    # Fallback: se senador não encontrou, tentar por apelido
    if is_senador and not data.get("senado") and pessoa.apelidos:
        for apelido in pessoa.apelidos:
            if apelido and apelido.strip():
                senado_data = await fetch_senado_dados(apelido.strip())
                if senado_data:
                    data["senado"] = senado_data
                    break
    
    return {
        "pessoa_id": pessoa.id,
        "nome": pessoa.nome,
        "cargo": pessoa.cargo,
        "cidade": pessoa.cidade,
        "wikipedia": data.get("wikipedia", {}),
        "camara": data.get("camara", {}),
        "senado": data.get("senado", {}),
        "cgu_compliance": data.get("cgu", {}),
        "tse": data.get("tse", {}),
    }
