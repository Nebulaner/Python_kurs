"""Обнаружение реплик: периодический опрос /health пиров.

Нода хранит список живых пиров и умеет обновлять его.
Новые пиры, добавленные в PEERS, автоматически подхватываются.
"""

from __future__ import annotations

import logging
import threading
import time

import httpx

logger = logging.getLogger(__name__)


class PeerRegistry:
    def __init__(self, configured: list[str], timeout: float = 2.0) -> None:
        self._configured = [p.rstrip("/") for p in configured if p]
        self._alive: dict[str, bool] = {p: False for p in self._configured}
        self._timeout = timeout
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)

    def _loop(self) -> None:
        while not self._stop.is_set():
            self.refresh()
            self._stop.wait(5.0)

    def refresh(self) -> None:
        for base in self._configured:
            alive = False
            try:
                r = httpx.get(f"{base}/health", timeout=self._timeout)
                alive = r.status_code == 200
            except httpx.HTTPError:
                alive = False
            with self._lock:
                prev = self._alive.get(base, False)
                self._alive[base] = alive
                if alive and not prev:
                    logger.info("peer joined: %s", base)
                if not alive and prev:
                    logger.info("peer left: %s", base)

    @property
    def alive(self) -> list[str]:
        with self._lock:
            return [p for p, ok in self._alive.items() if ok]

    @property
    def all_known(self) -> list[str]:
        return list(self._configured)