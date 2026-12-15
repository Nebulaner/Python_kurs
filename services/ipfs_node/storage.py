"""Интерфейсы хранилища и реализации: in-memory и Postgres."""

from __future__ import annotations

from abc import ABC, abstractmethod

from . import db as _db
from .core import Manifest


class BlockStore(ABC):
    @abstractmethod
    def get(self, cid: str) -> bytes | None: ...

    @abstractmethod
    def put(self, cid: str, data: bytes) -> None: ...

    @abstractmethod
    def has(self, cid: str) -> bool: ...


class ManifestStore(ABC):
    @abstractmethod
    def get(self, cid: str) -> Manifest | None: ...

    @abstractmethod
    def put(self, cid: str, manifest: Manifest) -> None: ...


class InMemoryBlockStore(BlockStore):
    def __init__(self) -> None:
        self._data: dict[str, bytes] = {}

    def get(self, cid: str) -> bytes | None:
        return self._data.get(cid)

    def put(self, cid: str, data: bytes) -> None:
        self._data[cid] = data

    def has(self, cid: str) -> bool:
        return cid in self._data


class InMemoryManifestStore(ManifestStore):
    def __init__(self) -> None:
        self._data: dict[str, Manifest] = {}

    def get(self, cid: str) -> Manifest | None:
        return self._data.get(cid)

    def put(self, cid: str, manifest: Manifest) -> None:
        self._data[cid] = manifest


def _manifest_to_body(manifest: Manifest) -> dict:
    return {
        "version": manifest.version,
        "filename": manifest.filename,
        "size": manifest.size,
        "chunk_size": manifest.chunk_size,
        "chunks": manifest.chunks,
    }


class PostgresBlockStore(BlockStore):
    def get(self, cid: str) -> bytes | None:
        Session = _db.get_session_factory()
        with Session() as s:
            row = s.get(_db.BlockRow, cid)
            return row.data if row is not None else None

    def put(self, cid: str, data: bytes) -> None:
        Session = _db.get_session_factory()
        with Session() as s:
            if s.get(_db.BlockRow, cid) is None:
                s.add(_db.BlockRow(cid=cid, data=data, size=len(data)))
                s.commit()

    def has(self, cid: str) -> bool:
        Session = _db.get_session_factory()
        with Session() as s:
            return s.get(_db.BlockRow, cid) is not None


class PostgresManifestStore(ManifestStore):
    def get(self, cid: str) -> Manifest | None:
        Session = _db.get_session_factory()
        with Session() as s:
            row = s.get(_db.ManifestRow, cid)
            return Manifest.from_dict(row.body) if row is not None else None

    def put(self, cid: str, manifest: Manifest) -> None:
        Session = _db.get_session_factory()
        with Session() as s:
            if s.get(_db.ManifestRow, cid) is None:
                s.add(_db.ManifestRow(cid=cid, body=_manifest_to_body(manifest)))
                s.commit()