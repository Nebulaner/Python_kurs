from __future__ import annotations

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    cid: str = Field(..., description="CID манифеста (хэш его канонического JSON)")
    filename: str
    size: int
    chunk_size: int
    chunks: list[str]


class ManifestResponse(BaseModel):
    version: int
    filename: str
    size: int
    chunk_size: int
    chunks: list[str]


class ErrorResponse(BaseModel):
    detail: str


class PeersResponse(BaseModel):
    node_id: str
    configured: list[str]
    alive: list[str]