import pytest

from src.core.config import Settings


def test_production_requires_strong_jwt_secret():
    with pytest.raises(ValueError):
        Settings(
            environment="production",
            debug=False,
            jwt_secret="fraca",
        )


def test_production_rejects_default_secret():
    with pytest.raises(ValueError):
        Settings(
            environment="production",
            debug=False,
            jwt_secret="radar-reputacional-super-secret-key-change-in-production",
        )


def test_production_rejects_debug_true():
    with pytest.raises(ValueError):
        Settings(
            environment="production",
            debug=True,
            jwt_secret="chave-super-forte-para-producao-123456",
        )
