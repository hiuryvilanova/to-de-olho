"""
Radar Reputacional — Sentiment Analyzer

Uses pysentimiento for Portuguese sentiment analysis,
keyword matching for theme classification and risk detection.
"""

import re
from dataclasses import dataclass

# Critical (risk) keywords — with severity weights
PALAVRAS_CRITICAS = [
    "denúncia", "denúncias", "investigação", "investigado", "operação",
    "fraude", "fraudulento", "prisão", "preso", "corrupção", "corrupto",
    "processo", "processado", "licitação", "irregular", "inelegível",
    "irregularidade", "condenação", "condenado", "cassação", "cassado",
    "escândalo", "improbidade", "multa", "multado", "desvio", "desviou",
    "lavagem", "propina", "suborno", "acusação", "acusado", "réu",
    "indiciado", "suspeito", "mandato", "afastado", "impeachment",
    "inquérito", "busca e apreensão", "interceptação", "delação",
    "colaboração premiada", "calúnia", "difamação", "peculato",
    "enriquecimento ilícito", "sonegação", "evasão fiscal",
    "caixa dois", "organização criminosa", "quadrilha", "milicia",
    "assedio", "assédio", "abuso de poder", "nepotismo",
]

# Palavras de risco grave (peso 2x no cálculo)
PALAVRAS_RISCO_GRAVE = {
    "condenado", "preso", "lavagem", "propina", "réu",
    "impeachment", "cassado", "delação", "organização criminosa",
    "peculato", "enriquecimento ilícito", "caixa dois",
}

# Positive keywords
PALAVRAS_POSITIVAS = [
    "premiação", "premiado", "reconhecimento", "reconhecido", "entrega",
    "inauguração", "inaugurou", "projeto", "resultado", "apoio",
    "investimento", "solução", "melhoria", "benefício", "aprovação",
    "aprovado", "conquista", "homenagem", "homenageado", "destaque",
    "inovação", "crescimento", "avanço", "sucesso", "excelência",
    "transparência", "eficiência",
]

# Theme keywords
TEMAS_KEYWORDS = {
    "política": ["político", "política", "eleição", "partido", "mandato", "governador", "prefeito", "deputado", "senador", "vereador", "câmara", "assembleia"],
    "saúde": ["saúde", "hospital", "upa", "sus", "médico", "vacina", "pandemia", "covid", "doença"],
    "educação": ["educação", "escola", "universidade", "professor", "aluno", "ensino", "bolsa", "enem", "vestibular"],
    "segurança pública": ["segurança", "polícia", "crime", "violência", "assalto", "homicídio", "operação policial"],
    "meio ambiente": ["meio ambiente", "ambiental", "desmatamento", "sustentável", "clima", "poluição", "ibama"],
    "corrupção": ["corrupção", "desvio", "propina", "lavagem", "improbidade", "lava jato", "operação"],
    "licitação": ["licitação", "contrato", "pregão", "concorrência", "obra pública"],
    "economia": ["economia", "inflação", "pib", "dólar", "juros", "banco central", "selic", "emprego", "desemprego"],
    "justiça": ["justiça", "tribunal", "juiz", "processo", "condenação", "absolvição", "ministério público", "promotor"],
    "infraestrutura": ["infraestrutura", "obra", "rodovia", "saneamento", "transporte", "mobilidade", "pavimentação"],
    "tecnologia": ["tecnologia", "digital", "inovação", "startup", "inteligência artificial", "dados"],
    "empresa": ["empresa", "empresário", "negócio", "empreendedor", "corporação", "mercado"],
    "campanha eleitoral": ["campanha", "candidato", "eleição", "urna", "voto", "propaganda eleitoral"],
    "religião": ["religião", "igreja", "pastor", "padre", "fé", "evangélico", "católico"],
    "agricultura": ["agricultura", "agronegócio", "safra", "rural", "produtor", "pecuaria", "fazenda"],
    "cultura": ["cultura", "museu", "teatro", "cinema", "artista", "festival", "patrimônio"],
    "esporte": ["esporte", "futebol", "olimpíada", "atleta", "campeonato", "copa"],
    "habitação": ["habitação", "moradia", "minha casa", "imóvel", "aluguel", "sem teto"],
    "defesa": ["defesa", "forças armadas", "exército", "marinha", "aeronáutica", "militar"],
    "relações internacionais": ["diplomacia", "embaixada", "relações exteriores", "itamaraty", "acordo internacional"],
}


@dataclass
class SentimentResult:
    sentimento: str  # positivo, negativo, neutro, misto
    score: float  # 0.0 to 1.0
    detalhes: dict


@dataclass
class ThemeResult:
    tema_principal: str
    temas_secundarios: list[str]


@dataclass
class RiskResult:
    risco: str  # alto, medio, baixo, nenhum
    palavras_encontradas: list[str]


class AnalisadorSentimento:
    """Sentiment analyzer for Brazilian Portuguese text."""

    def __init__(self):
        self._analyzer = None

    def _get_analyzer(self):
        """Lazy-load the NLP model (heavy, only load when needed)."""
        if self._analyzer is None:
            try:
                from pysentimiento import create_analyzer
                self._analyzer = create_analyzer(task="sentiment", lang="pt")
            except Exception:
                # Fallback: keyword-based analysis
                self._analyzer = "fallback"
        return self._analyzer

    def analisar(self, texto: str) -> SentimentResult:
        """Analyze sentiment of Portuguese text."""
        analyzer = self._get_analyzer()

        if analyzer == "fallback":
            return self._analyze_keywords(texto)

        try:
            result = analyzer.predict(texto[:512])  # Limit input length
            probas = result.probas

            pos = probas.get("POS", 0)
            neg = probas.get("NEG", 0)
            neu = probas.get("NEU", 0)

            # Determine sentiment
            if pos > 0.3 and neg > 0.3:
                sentimento = "misto"
                score = 0.5
            elif pos > neg and pos > neu:
                sentimento = "positivo"
                score = pos
            elif neg > pos and neg > neu:
                sentimento = "negativo"
                score = neg
            else:
                sentimento = "neutro"
                score = neu

            return SentimentResult(
                sentimento=sentimento,
                score=round(score, 3),
                detalhes={"pos": round(pos, 3), "neg": round(neg, 3), "neu": round(neu, 3)},
            )
        except Exception:
            return self._analyze_keywords(texto)

    def _analyze_keywords(self, texto: str) -> SentimentResult:
        """Fallback keyword-based sentiment analysis."""
        texto_lower = texto.lower()
        pos_count = sum(1 for w in PALAVRAS_POSITIVAS if w in texto_lower)
        neg_count = sum(1 for w in PALAVRAS_CRITICAS if w in texto_lower)

        if pos_count > 0 and neg_count > 0:
            sentimento = "misto"
            score = 0.5
        elif pos_count > neg_count:
            sentimento = "positivo"
            score = min(0.9, 0.5 + pos_count * 0.1)
        elif neg_count > pos_count:
            sentimento = "negativo"
            score = min(0.9, 0.5 + neg_count * 0.1)
        else:
            sentimento = "neutro"
            score = 0.6

        return SentimentResult(
            sentimento=sentimento,
            score=round(score, 3),
            detalhes={"method": "keywords", "pos_hits": pos_count, "neg_hits": neg_count},
        )

    def classificar_tema(self, texto: str) -> ThemeResult:
        """Classify the theme of a text based on keyword matching."""
        texto_lower = texto.lower()
        scores: dict[str, int] = {}

        for tema, keywords in TEMAS_KEYWORDS.items():
            count = sum(1 for kw in keywords if kw in texto_lower)
            if count > 0:
                scores[tema] = count

        if not scores:
            return ThemeResult(tema_principal="outros", temas_secundarios=[])

        sorted_temas = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        principal = sorted_temas[0][0]
        secundarios = [t[0] for t in sorted_temas[1:4]]  # Top 3 secondary

        return ThemeResult(tema_principal=principal, temas_secundarios=secundarios)

    def detectar_risco(self, texto: str) -> RiskResult:
        """Detect reputation risk based on critical keywords with severity weighting."""
        texto_lower = texto.lower()
        encontradas = [w for w in PALAVRAS_CRITICAS if w in texto_lower]

        # Calculate weighted score: grave words count 2x
        score = 0
        for w in encontradas:
            score += 2 if w in PALAVRAS_RISCO_GRAVE else 1

        # Check for positive context that mitigates risk
        positivas = [w for w in PALAVRAS_POSITIVAS if w in texto_lower]

        if score >= 5:
            risco = "alto"
        elif score >= 2:
            # If positive context outweighs, downgrade
            if len(positivas) > len(encontradas):
                risco = "baixo"
            else:
                risco = "medio"
        elif score >= 1:
            # Single low-severity keyword: consider context
            risco = "baixo" if positivas else "medio"
        else:
            risco = "nenhum"

        return RiskResult(risco=risco, palavras_encontradas=encontradas)


# Singleton
_analyzer: AnalisadorSentimento | None = None


def get_analyzer() -> AnalisadorSentimento:
    global _analyzer
    if _analyzer is None:
        _analyzer = AnalisadorSentimento()
    return _analyzer
