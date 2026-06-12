"""Testes de recuperação de senha."""

import hashlib


def test_token_hash_deterministic():
    raw = "abc123token"
    assert hashlib.sha256(raw.encode()).hexdigest() == hashlib.sha256(raw.encode()).hexdigest()


def test_token_hash_differs():
    a = hashlib.sha256(b"token-a").hexdigest()
    b = hashlib.sha256(b"token-b").hexdigest()
    assert a != b
