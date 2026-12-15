"""Чистые функции мини-IPFS: чанкование, CID, манифест, сборка."""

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
    return hashlib.sha256(data).hexdigest()


def chunk_bytes(data: bytes, chunk_size: int) -> list[bytes]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    return [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)]


def build_manifest(
    filename: str, data: bytes, chunk_size: int
) -> tuple[Manifest, list[tuple[str, bytes]]]:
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
    return cid_of(manifest.to_canonical_json())


def assemble(manifest: Manifest, get_block: Callable[[str], bytes]) -> bytes:
    parts: Iterable[bytes] = (get_block(cid) for cid in manifest.chunks)
    result = b"".join(parts)
    if len(result) != manifest.size:
        raise ValueError(
            f"assembled size {len(result)} != manifest size {manifest.size}"
        )
    return result