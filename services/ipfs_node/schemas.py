from __future__ import annotations

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    cid: str = Field(..., description="CID манифеста (хэш его канонического JSON)")
    filename: str
    size: int = Field(..., description="Размер исходного файла в байтах")
    chunk_size: int
    chunks: list[str] = Field(..., description="CID чанков в порядке сборки")


class ManifestResponse(BaseModel):
    version: int
    filename: str
    size: int
    chunk_size: int
    chunks: list[str]


class ErrorResponse(BaseModel):
    detail: str