"""Чистые функции мини-IPFS: чанкование, CID, манифест, сборка.

Никаких обращений к сети или БД — только bytes in / bytes out.
Именно поэтому их легко покрыть юнит-тестами.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Callable, Iterable

MANIFEST_VERSION = 1


@dataclass(frozen=True)
class Manifest:
    version: int
    filename: str
    size: int
    chunk_size: int
    chunks: list[str]

    def to_canonical_json(self) -> bytes:
        """Каноническая сериализация: одинаковая на всех нодах.

        sort_keys + компактные разделители -> CID манифеста стабилен.
        """
        payload = {
            "version": self.version,
            "filename": self.filename,
            "size": self.size,
            "chunk_size": self.chunk_size,
            "chunks": self.chunks,
        }
        return json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")

    @classmethod
    def from_dict(cls, data: dict) -> "Manifest":
        return cls(
            version=data["version"],
            filename=data["filename"],
            size=data["size"],
            chunk_size=data["chunk_size"],
            chunks=list(data["chunks"]),
        )

    @classmethod
    def from_json(cls, raw: bytes) -> "Manifest":
        return cls.from_dict(json.loads(raw.decode("utf-8")))


def cid_of(data: bytes) -> str:
    """CID = sha256 в hex. 64 символа, детерминированно."""
    return hashlib.sha256(data).hexdigest()


def chunk_bytes(data: bytes, chunk_size: int) -> list[bytes]:
    """Режет данные на чанки фиксированного размера.

    Последний чанк может быть короче. Пустые данные -> пустой список
    (файл нулевого размера — валидный кейс, манифест с chunks=[]).
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    return [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)]


def build_manifest(
    filename: str, data: bytes, chunk_size: int
) -> tuple[Manifest, list[tuple[str, bytes]]]:
    """Возвращает манифест и список (cid, chunk_bytes) в правильном порядке."""
    chunks = chunk_bytes(data, chunk_size)
    blocks = [(cid_of(chunk), chunk) for chunk in chunks]
    manifest = Manifest(
        version=MANIFEST_VERSION,
        filename=filename,
        size=len(data),
        chunk_size=chunk_size,
        chunks=[cid for cid, _ in blocks],
    )
    return manifest, blocks


def manifest_cid(manifest: Manifest) -> str:
    """CID манифеста = хэш его канонического JSON."""
    return cid_of(manifest.to_canonical_json())


def assemble(
    manifest: Manifest,
    get_block: Callable[[str], bytes],
) -> bytes:
    """Собирает файл из манифеста, запрашивая блоки через get_block.

    get_block — любая функция cid -> bytes (локальная БД, пир, кэш).
    Если блока нет, get_block сам бросает исключение — здесь не глотаем.
    """
    parts: Iterable[bytes] = (get_block(cid) for cid in manifest.chunks)
    result = b"".join(parts)
    if len(result) != manifest.size:
        raise ValueError(
            f"assembled size {len(result)} != manifest size {manifest.size}"
        )
    return result