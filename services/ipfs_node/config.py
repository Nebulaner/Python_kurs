from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    chunk_size: int = 1024 * 1024          # 1 MB
    ipfs_peer: str | None = None           # основной напарник
    peers: str = ""                        # список через запятую (доп. задание 2)
    database_url: str = ""                 # пусто -> in-memory
    peer_timeout: float = 5.0
    node_id: str = "ipfs-node"

    @property
    def peer_list(self) -> list[str]:
        items: list[str] = []
        if self.ipfs_peer:
            items.append(self.ipfs_peer.strip().rstrip("/"))
        for p in self.peers.split(","):
            p = p.strip().rstrip("/")
            if p and p not in items:
                items.append(p)
        return items


@lru_cache
def get_settings() -> Settings:
    return Settings()