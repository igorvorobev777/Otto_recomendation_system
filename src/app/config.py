from importlib.metadata import PackageNotFoundError, version

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


def get_app_version() -> str:
    try:
        return version("app")
    except PackageNotFoundError:
        return "0.0.0-dev"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "app"
    app_version: str = get_app_version()

    log_level: str = "INFO"
    log_json: bool = False

    postgres_user: str = "postgres"
    postgres_password: str = "postgres"  # noqa: S105
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "app_db"
    db_connect_timeout: float = 3.0

    @computed_field
    @property
    def postgres_dsn(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
