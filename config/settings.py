from pydantic import Field, PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    llm_api_key: str = ""
    llm_model: str = "gpt-3.5-turbo"
    llm_timeout: PositiveInt = 30
    llm_max_tokens: PositiveInt = 500
    llm_temperature: float = Field(default=0.7, ge=0, le=2)
    llm_base_url: str = "https://api.openai.com/v1"

    cache_ttl: PositiveInt = 3600
    cache_maxsize: int = 1000

    log_level: str = "INFO"

    host: str = "127.0.0.1"
    port: PositiveInt = 8000
    reload: bool = False


settings = Settings()