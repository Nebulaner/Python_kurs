from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    chunk_size: int = 1024 * 1024          # 1 MB
    ipfs_peer: str | None = None           # http://ipfs-node-2:8000
    database_url: str = ""                 # пусто -> in-memory
    peer_timeout: float = 5.0


@lru_cache
def get_settings() -> Settings:
    return Settings()