from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./cashbacker.db"
    app_cors_origins: str = "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173"
    session_cookie_secure: bool = True
    session_ttl_days: int = 30
    enable_docs: bool = True
    voice_stt_enabled: bool = True
    voice_stt_model: str = "gigaam-v3-e2e-rnnt"
    voice_stt_quantization: str = "int8"
    voice_stt_device: str = "cpu"
    voice_stt_compute_type: str = "int8"
    voice_stt_cpu_threads: int = 4
    voice_llm_url: str = ""
    voice_llm_model: str = "qwen2.5:1.5b"
    voice_llm_timeout_sec: float = 4.0
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.app_cors_origins.split(",") if origin.strip()]


settings = Settings()
