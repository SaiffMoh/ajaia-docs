from app.core.config import normalize_database_url


def test_neon_url_is_normalised_for_asyncpg():
    url, args = normalize_database_url("postgres://u:p@host.neon.tech/db?sslmode=require&channel_binding=require")
    assert url == "postgresql+asyncpg://u:p@host.neon.tech/db"
    assert args == {"ssl": True}


def test_plain_url_keeps_no_ssl():
    url, args = normalize_database_url("postgresql://u:p@localhost:5462/db")
    assert url == "postgresql+asyncpg://u:p@localhost:5462/db" and args == {}


def test_prod_refuses_weak_or_default_jwt_secret():
    import pytest
    from pydantic import ValidationError

    from app.core.config import DEV_JWT_SECRET, Settings

    for secret in (DEV_JWT_SECRET, "short"):
        with pytest.raises(ValidationError):
            Settings(app_env="prod", jwt_secret=secret)
    assert Settings(app_env="prod", jwt_secret="x" * 32).app_env == "prod"
    assert Settings(app_env="dev", jwt_secret=DEV_JWT_SECRET).jwt_secret == DEV_JWT_SECRET  # dev allows default


def test_token_without_exp_is_rejected():
    import jwt
    import pytest

    from app.core.config import get_settings
    from app.core.errors import Unauthorized
    from app.core.security import decode_access_token

    token = jwt.encode({"sub": "1"}, get_settings().jwt_secret, algorithm="HS256")
    with pytest.raises(Unauthorized):
        decode_access_token(token)
