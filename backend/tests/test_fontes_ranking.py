from src.fontes.service import _calcular_score_fonte, _sugerir_peso


def test_calcular_score_fonte_intervalo():
    score = _calcular_score_fonte(
        peso=1.5,
        total=10,
        positivas=6,
        negativas=2,
        alto_risco=1,
    )
    assert 0.0 <= score <= 100.0


def test_sugerir_peso_por_score():
    assert _sugerir_peso(80) == 2.0
    assert _sugerir_peso(60) == 1.5
    assert _sugerir_peso(40) == 1.0
    assert _sugerir_peso(20) == 0.7
