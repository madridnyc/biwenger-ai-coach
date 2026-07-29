from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Biwenger AI Coach"
    APP_VERSION: str = "0.1.0"

    DATABASE_URL: str = "sqlite:///./biwenger.db"

    BIWENGER_EMAIL: str | None = None
    BIWENGER_PASSWORD: str | None = None
    BIWENGER_LEAGUE_ID: int | None = None
    BIWENGER_USER_ID: int | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
    )


settings = Settings()