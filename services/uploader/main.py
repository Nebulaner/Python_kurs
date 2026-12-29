from __future__ import annotations

import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .generator import generate_txt

logger = logging.getLogger("uploader")
logging.basicConfig(level=logging.INFO)

NODE_URL = os.environ.get("NODE_URL", "http://ipfs-node-1:8000")
INTERVAL = float(os.environ.get("UPLOAD_INTERVAL", "15"))


class UploadResult(BaseModel):
    cid: str
    filename: str
    size: int
    chunks: list[str]
    node: str


async def _upload_once() -> UploadResult:
    data = generate_txt()
    filename = f"generated-{int(time.time())}.txt"
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.put(
            f"{NODE_URL}/files", files={"file": (filename, data, "text/plain")}
        )
    if r.status_code != 200:
        raise HTTPException(
            status_code=502, detail=f"node error: {r.status_code} {r.text}"
        )
    body = r.json()
    logger.info("uploaded %s -> cid=%s", filename, body.get("cid"))
    return UploadResult(
        cid=body["cid"],
        filename=body["filename"],
        size=body["size"],
        chunks=body["chunks"],
        node=NODE_URL,
    )


async def _loop():
    while True:
        try:
            await _upload_once()
        except Exception as exc:
            logger.warning("upload failed: %s", exc)
        await asyncio.sleep(INTERVAL)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="uploader",
    version="0.1.0",
    description="Генерирует текстовый файл и отправляет его на ipfs-node.",
    lifespan=lifespan,
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/generate", response_model=UploadResult, tags=["uploader"])
async def generate_and_upload() -> UploadResult:
    return await _upload_once()