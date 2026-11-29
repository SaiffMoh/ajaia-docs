from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MAX_TITLE_LENGTH = 200
MAX_CONTENT_BYTES = 1 * 1024 * 1024
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
DEFAULT_TITLE = "Untitled document"

MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
DEV_JWT_SECRET = "dev-only-insecure-secret-change-me-in-prod"
MIN_JWT_SECRET_BYTES = 32

_DROPPED_QUERY_PARAMS = {"sslmode", "channel_binding"}


def normalize_database_url(url: str) -> tuple[str, dict]:
    """Return an asyncpg SQLAlchemy URL plus connect_args.

    Accepts postgres:// and postgresql:// (e.g. Neon) URLs. asyncpg rejects
    libpq-only query params like sslmode, so they are stripped and SSL is
    passed through connect_args instead.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+asyncpg://" + url[len(prefix):]
            break
    parts = urlsplit(url)
    query = parse_qsl(parts.query, keep_blank_values=True)
    sslmode = next((v for k, v in query if k == "sslmode"), None)
    kept = [(k, v) for k, v in query if k not in _DROPPED_QUERY_PARAMS]
    clean = urlunsplit(parts._replace(query=urlencode(kept)))
    connect_args = {"ssl": True} if sslmode in {"require", "verify-ca", "verify-full"} else {}
    return clean, connect_args


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://ajaia:ajaia@localhost:5462/ajaia"
    app_env: str = "dev"  # "prod" enforces a strong JWT_SECRET
    jwt_secret: str = DEV_JWT_SECRET
    jwt_ttl_minutes: int = 720
    seed_demo: bool = True
    static_dir: str | None = None

    @model_validator(mode="after")
    def _require_strong_secret_in_prod(self) -> "Settings":
        if self.app_env.lower() == "prod" and (
            self.jwt_secret == DEV_JWT_SECRET or len(self.jwt_secret.encode()) < MIN_JWT_SECRET_BYTES
        ):
            raise ValueError(f"APP_ENV=prod requires JWT_SECRET of at least {MIN_JWT_SECRET_BYTES} bytes (not the dev default)")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
