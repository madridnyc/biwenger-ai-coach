from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Biwenger AI Coach"
    APP_VERSION: str = "0.1.0"

    DATABASE_URL: str = "sqlite:///./biwenger.db"

    JWT_SECRET_KEY: str = "development-only-change-this-secret-key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173"
    )

    BIWENGER_EMAIL: str | None = None
    BIWENGER_PASSWORD: str | None = None
    BIWENGER_LEAGUE_ID: int | None = None
    BIWENGER_USER_ID: int | None = None
    BIWENGER_COMPETITION: str = "la-liga"
    BIWENGER_SCORE_ID: int = 5

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
