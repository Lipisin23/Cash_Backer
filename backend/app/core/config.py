from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./cashbacker.db"
    app_cors_origins: str = "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173"
    session_cookie_secure: bool = True
    session_ttl_days: int = 30
    enable_docs: bool = False
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.app_cors_origins.split(",") if origin.strip()]


settings = Settings()
