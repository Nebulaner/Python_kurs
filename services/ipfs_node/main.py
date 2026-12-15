"""FastAPI-приложение мини-IPFS-ноды.

Этап 3: хранилище выбирается по DATABASE_URL (Postgres или in-memory).
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, Response, UploadFile

from . import db as _db
from .config import get_settings
from .core import assemble, build_manifest, manifest_cid
from .schemas import ErrorResponse, ManifestResponse, UploadResponse
from .storage import (
    BlockStore,
    InMemoryBlockStore,
    InMemoryManifestStore,
    ManifestStore,
    PostgresBlockStore,
    PostgresManifestStore,
)


def _build_stores() -> tuple[BlockStore, ManifestStore]:
    settings = get_settings()
    if settings.database_url:
        _db.init_db(settings.database_url)
        return PostgresBlockStore(), PostgresManifestStore()
    return InMemoryBlockStore(), InMemoryManifestStore()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _block_store, _manifest_store
    _block_store, _manifest_store = _build_stores()
    yield
    _db.dispose_db()


app = FastAPI(
    title="ipfs-node",
    version="0.1.0",
    description=(
        "Упрощённый узел мини-IPFS: приём файла, разбиение на чанки, "
        "выдача блоков и манифестов."
    ),
    lifespan=lifespan,
)

_block_store: BlockStore = InMemoryBlockStore()
_manifest_store: ManifestStore = InMemoryManifestStore()


def get_block_store() -> BlockStore:
    return _block_store


def get_manifest_store() -> ManifestStore:
    return _manifest_store


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.put(
    "/files",
    response_model=UploadResponse,
    tags=["files"],
    summary="Загрузить файл",
    responses={400: {"model": ErrorResponse}},
)
async def upload_file(
    file: UploadFile = File(..., description="Файл для загрузки"),
    blocks: BlockStore = Depends(get_block_store),
    manifests: ManifestStore = Depends(get_manifest_store),
) -> UploadResponse:
    data = await file.read()
    filename = file.filename or "unnamed"

    settings = get_settings()
    try:
        manifest, chunk_pairs = build_manifest(filename, data, settings.chunk_size)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    for cid, chunk in chunk_pairs:
        blocks.put(cid, chunk)
    m_cid = manifest_cid(manifest)
    manifests.put(m_cid, manifest)

    return UploadResponse(
        cid=m_cid,
        filename=manifest.filename,
        size=manifest.size,
        chunk_size=manifest.chunk_size,
        chunks=manifest.chunks,
    )


@app.get(
    "/files/{cid}",
    tags=["files"],
    summary="Скачать файл по CID манифеста",
    responses={404: {"model": ErrorResponse}},
)
def download_file(
    cid: str,
    blocks: BlockStore = Depends(get_block_store),
    manifests: ManifestStore = Depends(get_manifest_store),
) -> Response:
    manifest = manifests.get(cid)
    if manifest is None:
        raise HTTPException(status_code=404, detail=f"manifest {cid} not found")

    def get_block(block_cid: str) -> bytes:
        chunk = blocks.get(block_cid)
        if chunk is None:
            raise HTTPException(status_code=404, detail=f"block {block_cid} not found")
        return chunk

    try:
        content = assemble(manifest, get_block)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return Response(
        content=content,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{manifest.filename}"',
            "X-File-CID": cid,
        },
    )


@app.get(
    "/manifests/{cid}",
    response_model=ManifestResponse,
    tags=["manifests"],
    summary="Получить манифест по CID",
    responses={404: {"model": ErrorResponse}},
)
def get_manifest(
    cid: str,
    manifests: ManifestStore = Depends(get_manifest_store),
) -> ManifestResponse:
    manifest = manifests.get(cid)
    if manifest is None:
        raise HTTPException(status_code=404, detail=f"manifest {cid} not found")
    return ManifestResponse(
        version=manifest.version,
        filename=manifest.filename,
        size=manifest.size,
        chunk_size=manifest.chunk_size,
        chunks=manifest.chunks,
    )


@app.get(
    "/blocks/{cid}",
    tags=["blocks"],
    summary="Получить один блок по CID",
    responses={404: {"model": ErrorResponse}},
)
def get_block(
    cid: str,
    blocks: BlockStore = Depends(get_block_store),
) -> Response:
    data = blocks.get(cid)
    if data is None:
        raise HTTPException(status_code=404, detail=f"block {cid} not found")
    return Response(content=data, media_type="application/octet-stream")