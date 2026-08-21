from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Biwenger AI Coach"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    ROOT_PATH: str = ""

    DATABASE_URL: str = "sqlite:///./biwenger.db"

    JWT_SECRET_KEY: str = "development-only-change-this-secret-key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    CREDENTIAL_ENCRYPTION_KEY: str | None = None

    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173"
    )

    BIWENGER_EMAIL: str | None = None
    BIWENGER_PASSWORD: str | None = None
    BIWENGER_LEAGUE_ID: int | None = None
    BIWENGER_USER_ID: int | None = None
    BIWENGER_COMPETITION: str = "la-liga"
    BIWENGER_SCORE_ID: int = 5

    REDIS_URL: str | None = None

    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-5-mini"

    TELEGRAM_BOT_TOKEN: str | None = None
    TELEGRAM_WEBHOOK_SECRET: str | None = None

    LALIGA_FANTASY_CLIENT_ID: str | None = None
    LALIGA_FANTASY_CLIENT_SECRET: str | None = None
    LALIGA_FANTASY_REDIRECT_URI: str | None = None

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        case_sensitive=True,
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.APP_ENV.lower() not in {"production", "staging"}:
            return self

        if self.JWT_SECRET_KEY == "development-only-change-this-secret-key":
            raise ValueError(
                "JWT_SECRET_KEY debe configurarse fuera del valor de desarrollo."
            )

        if not self.CREDENTIAL_ENCRYPTION_KEY:
            raise ValueError(
                "CREDENTIAL_ENCRYPTION_KEY es obligatoria en producción."
            )

        return self


settings = Settings()
