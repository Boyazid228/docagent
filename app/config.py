from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str
    embedding_model: str = "BAAI/bge-m3"
    embedding_dim: int = 1024
    embedding_device: str = "cpu"

    ollama_url: str = "http://localhost:11434" 
    llm_model: str = "exaone3.5:2.4b"

    min_score: float = 0.45


@lru_cache
def get_settings():
    return Settings()
