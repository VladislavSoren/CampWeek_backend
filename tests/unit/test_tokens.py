from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from jose import jwt

from core.tokens import TokenService, bearer_token


@pytest.fixture
def service():
    return TokenService("a" * 64, "b" * 64)


def test_access_and_refresh_have_separate_scope(service):
    access = service.issue(7)
    refresh = service.issue(7, refresh=True)
    assert service.decode(access)["sub"] == "7"
    assert service.decode(refresh, refresh=True)["scope"] == "refresh_token"
    with pytest.raises(HTTPException) as error:
        service.decode(refresh)
    assert error.value.status_code == 401


@pytest.mark.parametrize(
    "value", [None, "", "Basic abc", "Bearer", "prefixBearer abc", "Bearer a b"]
)
def test_bad_header_is_controlled(value):
    with pytest.raises(HTTPException) as error:
        bearer_token(value)
    assert error.value.status_code == 403


def test_scheme_is_case_insensitive():
    assert bearer_token("bearer abc") == "abc"


@pytest.mark.parametrize("token", [None, "", "broken.token", "x" * 8193])
def test_invalid_tokens_are_not_server_errors(service, token):
    with pytest.raises(HTTPException) as error:
        service.decode(token)
    assert error.value.status_code == 401


def test_expired_token_is_rejected(service):
    token = jwt.encode(
        {
            "sub": "7",
            "scope": "access_token",
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        },
        service.access_key,
    )
    with pytest.raises(HTTPException):
        service.decode(token)


@pytest.mark.parametrize(
    "payload",
    [
        {"sub": "7", "exp": 4102444800},
        {"sub": "bad", "scope": "access_token", "exp": 4102444800},
        {"sub": "7", "scope": "access_token"},
    ],
)
def test_missing_or_wrong_claims_are_rejected(service, payload):
    with pytest.raises(HTTPException):
        service.decode(jwt.encode(payload, service.access_key))
