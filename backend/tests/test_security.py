from src.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verify():
    plain = "senha-super-segura-123"
    hashed = hash_password(plain)

    assert hashed != plain
    assert verify_password(plain, hashed) is True
    assert verify_password("outra-senha", hashed) is False


def test_create_and_decode_access_token():
    token = create_access_token({"sub": "42", "email": "teste@exemplo.com"})
    payload = decode_access_token(token)

    assert payload is not None
    assert payload["sub"] == "42"
    assert payload["email"] == "teste@exemplo.com"
