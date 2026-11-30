from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    salon_timezone: str = "America/New_York"
    ollama_model: str = "qwen3:8b"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
