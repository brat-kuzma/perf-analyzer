from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gigachat_credentials: str = ""
    gigachat_model: str = "GigaChat-Pro"
    gigachat_scope: str = "GIGACHAT_API_PERS"
    gigachat_verify_ssl: bool = True

    openrouter_api_key: str = ""
    openrouter_model: str = "google/gemini-2.0-flash-001"
    openrouter_vision_model: str = "google/gemini-2.0-flash-001"

    llm_provider: str = "auto"  # gigachat | openrouter | auto

    llm_max_input_tokens: int = 8000
    llm_max_output_tokens: int = 4096

    app_log_level: str = "INFO"
    cors_allowed_origins: str = "*"

    model_config = {"env_file": ".env", "extra": "ignore"}

    def get_cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]


settings = Settings()
