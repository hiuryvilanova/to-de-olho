"""Testes do serviço V3."""

from src.pessoas.service import calculate_ierp


def test_calculate_ierp_balanced():
    score = calculate_ierp(5, 5, 5, 5)
    assert 0 <= score <= 100


def test_calculate_ierp_empty():
    assert calculate_ierp(0, 0, 0, 0) == 50.0


def test_calculate_ierp_positive_dominant():
    score = calculate_ierp(10, 0, 0, 0)
    assert score > 50
