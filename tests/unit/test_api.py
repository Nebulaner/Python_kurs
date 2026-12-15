import pytest
from fastapi.testclient import TestClient

from ipfs_node.config import get_settings
from ipfs_node.main import app, _block_store, _manifest_store


@pytest.fixture(autouse=True)
def clean_stores(monkeypatch):
    """Каждый тест — с чистого хранилища и с чанком 4 байта."""
    monkeypatch.setenv("CHUNK_SIZE", "4")
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    _block_store._data.clear()
    _manifest_store._data.clear()
    yield
    _block_store._data.clear()
    _manifest_store._data.clear()
    get_settings.cache_clear()


@pytest.fixture
def client():
    return TestClient(app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_upload_and_download_roundtrip(client):
    payload = b"AAAABBBBCC"
    r = client.put("/files", files={"file": ("hello.bin", payload)})
    assert r.status_code == 200
    body = r.json()
    assert body["size"] == len(payload)
    assert body["chunk_size"] == 4
    assert len(body["chunks"]) == 3
    cid = body["cid"]

    r2 = client.get(f"/files/{cid}")
    assert r2.status_code == 200
    assert r2.content == payload


def test_manifest_endpoint(client):
    payload = b"hello world"
    upload = client.put("/files", files={"file": ("f.bin", payload)}).json()

    r = client.get(f"/manifests/{upload['cid']}")
    assert r.status_code == 200
    m = r.json()
    assert m["filename"] == "f.bin"
    assert m["size"] == len(payload)
    assert m["chunks"] == upload["chunks"]


def test_block_endpoint(client):
    payload = b"AAAABBBB"
    upload = client.put("/files", files={"file": ("f.bin", payload)}).json()

    r = client.get(f"/blocks/{upload['chunks'][0]}")
    assert r.status_code == 200
    assert r.content == b"AAAA"


def test_download_unknown_cid_returns_404(client):
    r = client.get("/files/deadbeef")
    assert r.status_code == 404
    assert "not found" in r.json()["detail"]


def test_manifest_unknown_cid_returns_404(client):
    assert client.get("/manifests/deadbeef").status_code == 404


def test_block_unknown_cid_returns_404(client):
    assert client.get("/blocks/deadbeef").status_code == 404


def test_upload_empty_file(client):
    r = client.put("/files", files={"file": ("empty.bin", b"")})
    assert r.status_code == 200
    body = r.json()
    assert body["size"] == 0
    assert body["chunks"] == []

    r2 = client.get(f"/files/{body['cid']}")
    assert r2.status_code == 200
    assert r2.content == b""


def test_upload_is_deduplicated(client):
    payload = b"AAAABBBBAAAA"
    upload = client.put("/files", files={"file": ("f.bin", payload)}).json()
    assert upload["chunks"][0] == upload["chunks"][2]
    assert len(_block_store._data) == 2