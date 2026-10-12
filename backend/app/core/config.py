from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Bauprüf-Tool"
    environment: str = "development"
    api_prefix: str = "/api/v1"

    # Groq KI (optional)
    # Wenn GROQ_API_KEY gesetzt ist, wird die KI-Funktion aktiviert.
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-120b"
    groq_base_url: str = "https://api.groq.com/openai/v1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


settings = Settings()
