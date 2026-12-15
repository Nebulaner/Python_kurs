"""HTTP-клиент к напарникам по IPFS_PEER / PEERS.

Возвращает None при недоступности или 404 — вызывающий код решает,
что отдать клиенту (404 в любом случае).
"""

from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)


class PeerClient:
    def __init__(self, peers: list[str], timeout: float = 5.0) -> None:
        self.peers = [p.rstrip("/") for p in peers if p]
        self.timeout = timeout

    @property
    def enabled(self) -> bool:
        return bool(self.peers)

    def fetch_block(self, cid: str) -> bytes | None:
        for base in self.peers:
            url = f"{base}/blocks/{cid}"
            try:
                r = httpx.get(url, timeout=self.timeout)
            except httpx.HTTPError as exc:
                logger.warning("peer %s fetch_block %s failed: %s", base, cid, exc)
                continue
            if r.status_code == 200:
                return r.content
            if r.status_code == 404:
                continue
            logger.warning("peer %s fetch_block %s: status %s", base, cid, r.status_code)
        return None

    def fetch_manifest(self, cid: str) -> dict | None:
        for base in self.peers:
            url = f"{base}/manifests/{cid}"
            try:
                r = httpx.get(url, timeout=self.timeout)
            except httpx.HTTPError as exc:
                logger.warning("peer %s fetch_manifest %s failed: %s", base, cid, exc)
                continue
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                continue
            logger.warning("peer %s fetch_manifest %s: status %s", base, cid, r.status_code)
        return None