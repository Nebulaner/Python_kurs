"""
1. загрузить файл на ноду 1, получить CID;
2. остановить ноду 1 (docker stop);
3. скачать файл по CID с ноды 2 — содержимое совпадает с оригиналом.

Запуск: pytest -m integration -v
Требует поднятый `docker compose up -d --wait` и порты 8001/8002 на хосте.
"""

from __future__ import annotations

import hashlib
import subprocess
import time

import httpx
import pytest

NODE1 = "http://127.0.0.1:8001"
NODE2 = "http://127.0.0.1:8002"

pytestmark = pytest.mark.integration


def _wait_until(predicate, timeout: float = 30.0, interval: float = 0.5):
    deadline = time.time() + timeout
    last_exc: Exception | None = None
    while time.time() < deadline:
        try:
            if predicate():
                return
        except Exception as exc:
            last_exc = exc
        time.sleep(interval)
    raise AssertionError(f"timeout waiting for condition; last error: {last_exc}")


def _compose(*args: str) -> None:
    subprocess.run(["docker", "compose", *args], check=True)


def test_replication_after_node1_stopped():
    # 0. обе ноды живы
    for url in (NODE1, NODE2):
        r = httpx.get(f"{url}/health", timeout=5.0)
        assert r.status_code == 200, f"{url} not healthy: {r.text}"

    payload = b"replication-test-" * 1000
    r = httpx.put(
        f"{NODE1}/files",
        files={"file": ("repl.bin", payload)},
        timeout=10.0,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    cid = body["cid"]
    assert body["size"] == len(payload)

    try:
        def node2_has_file() -> bool:
            rr = httpx.get(f"{NODE2}/files/{cid}", timeout=10.0)
            return rr.status_code == 200 and rr.content == payload

        _wait_until(node2_has_file, timeout=30.0)

        _compose("stop", "ipfs-node-1")

        r2 = httpx.get(f"{NODE2}/files/{cid}", timeout=10.0)
        assert r2.status_code == 200, r2.text
        assert r2.content == payload
        assert hashlib.sha256(r2.content).hexdigest() == hashlib.sha256(payload).hexdigest()
    finally:
        _compose("up", "-d", "--wait", "ipfs-node-1")