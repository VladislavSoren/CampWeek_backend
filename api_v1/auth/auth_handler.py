from core.tokens import TokenService


def _service() -> TokenService:
    from core import config

    return TokenService(
        config.SECRET_KEY_JWT,
        config.REFRESH_SECRET_KEY_JWT,
        config.settings.ALGORITHM,
        config.settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        config.settings.REFRESH_TOKEN_EXPIRE_MINUTES,
    )


def create_access_token(user_id) -> str:
    return _service().issue(user_id)


def create_refresh_token(user_id) -> str:
    return _service().issue(user_id, refresh=True)


def decode_access_token(token: str | None) -> dict:
    return _service().decode(token)


def decode_refresh_token(token: str | None) -> dict:
    return _service().decode(token, refresh=True)
