import logging
import warnings

from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)

_DEFAULT_KEY = "change-me-in-production-use-fernet-key"


class Settings(BaseSettings):
    app_name: str = "PipeWeaver"
    debug: bool = False

    database_url: str = "sqlite+aiosqlite:///./pipeweaver.db"
    database_echo: bool = False

    cors_origins: list[str] = ["http://localhost:3000"]

    encryption_key: str = _DEFAULT_KEY

    scheduler_enabled: bool = True

    max_concurrent_runs: int = 5
    node_timeout_seconds: int = 300

    model_config = {"env_prefix": "PW_", "env_file": ".env"}


settings = Settings()

if settings.encryption_key == _DEFAULT_KEY:
    warnings.warn(
        "PW_ENCRYPTION_KEY is using the default value. "
        "Set a proper Fernet key via environment variable for production use.",
        stacklevel=1,
    )
