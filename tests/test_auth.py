from datetime import timedelta

import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_jwt_creation_and_decode():
    token = create_access_token(
        subject="pytest-user",
        role="CUSTOMER",
    )

    payload = decode_access_token(token)

    assert payload["sub"] == "pytest-user"
    assert payload["role"] == "CUSTOMER"


def test_expired_jwt():
    token = create_access_token(
        subject="pytest-user",
        role="CUSTOMER",
        expires_delta=timedelta(seconds=-10),
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_password_hashing():
    password = "TestPassword@123"

    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("WrongPassword", hashed)


def test_invalid_password():
    hashed = hash_password("CorrectPassword@123")

    assert verify_password("WrongPassword@123", hashed) is False


def test_invalid_login(client, clean_database):
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "missing@example.com",
            "password": "WrongPassword@123",
        },
    )

    assert response.status_code == 401