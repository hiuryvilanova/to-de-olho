"""Testes de escopo de acesso multi-tenant."""

from src.core.access import (
    can_write,
    is_admin,
    is_global_admin,
    pessoa_scope_clause,
)


class FakeUser:
    def __init__(self, papel: str, organizacao_id: int | None = None, id: int = 1):
        self.papel = papel
        self.organizacao_id = organizacao_id
        self.id = id


def test_is_global_admin():
    assert is_global_admin(FakeUser("admin")) is True
    assert is_global_admin(FakeUser("admin", organizacao_id=1)) is False


def test_pessoa_scope_non_admin():
    user = FakeUser("analista", organizacao_id=5, id=10)
    clause = pessoa_scope_clause(user)
    assert clause is not None


def test_can_write_roles():
    assert can_write(FakeUser("admin")) is True
    assert can_write(FakeUser("analista")) is True
    assert can_write(FakeUser("leitor")) is False


def test_is_admin():
    assert is_admin(FakeUser("admin")) is True
    assert is_admin(FakeUser("analista")) is False
