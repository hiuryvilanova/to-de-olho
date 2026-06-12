from src.coleta.tasks import _calcular_confianca


def test_confianca_alta():
    texto = "João da Silva prefeito de Recife com apoio do partido ABC e empresa Delta."
    confianca = _calcular_confianca(
        texto=texto,
        nome="João da Silva",
        cidade="Recife",
        cargo="prefeito",
        empresa="Delta",
        partido="ABC",
        palavras_chave=["apoio", "projeto"],
    )
    assert confianca == "alta"


def test_confianca_media():
    texto = "João da Silva foi citado em matéria sobre licitação."
    confianca = _calcular_confianca(
        texto=texto,
        nome="João da Silva",
        cidade="Fortaleza",
        cargo="prefeito",
        empresa=None,
        partido=None,
        palavras_chave=["licitação"],
    )
    assert confianca == "media"


def test_confianca_baixa():
    texto = "Um político foi citado sem maiores detalhes."
    confianca = _calcular_confianca(
        texto=texto,
        nome="João da Silva",
        cidade="Recife",
        cargo="prefeito",
        empresa="Delta",
        partido="ABC",
        palavras_chave=["investimento"],
    )
    assert confianca == "baixa"
