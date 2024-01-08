from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "PipeWeaver"
    debug: bool = False

    database_url: str = "sqlite+aiosqlite:///./pipeweaver.db"
    database_echo: bool = False

    cors_origins: list[str] = ["http://localhost:3000"]

    encryption_key: str = "change-me-in-production-use-fernet-key"

    scheduler_enabled: bool = True

    max_concurrent_runs: int = 5
    node_timeout_seconds: int = 300

    model_config = {"env_prefix": "PW_", "env_file": ".env"}


settings = Settings()
