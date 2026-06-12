"""Testes de acesso e utilitários."""

from src.core.access import can_write, is_admin


class FakeUser:
    def __init__(self, papel: str):
        self.papel = papel


def test_is_admin():
    assert is_admin(FakeUser("admin")) is True
    assert is_admin(FakeUser("analista")) is False


def test_can_write():
    assert can_write(FakeUser("admin")) is True
    assert can_write(FakeUser("analista")) is True
    assert can_write(FakeUser("leitor")) is False
