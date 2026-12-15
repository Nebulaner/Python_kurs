import pytest

from ipfs_node.core import build_manifest, cid_of
from ipfs_node.storage import PostgresBlockStore, PostgresManifestStore

pytestmark = pytest.mark.integration


def test_block_put_get():
    store = PostgresBlockStore()
    data = b"hello block"
    cid = cid_of(data)

    assert store.has(cid) is False
    assert store.get(cid) is None

    store.put(cid, data)
    assert store.has(cid) is True
    assert store.get(cid) == data


def test_block_put_idempotent():
    store = PostgresBlockStore()
    data = b"same"
    cid = cid_of(data)
    store.put(cid, data)
    store.put(cid, data)
    assert store.get(cid) == data


def test_manifest_put_get():
    store = PostgresManifestStore()
    manifest, _ = build_manifest("f.bin", b"AAAABBBB", chunk_size=4)
    cid = "m" * 64
    store.put(cid, manifest)
    assert store.get(cid) == manifest


def test_manifest_get_missing_returns_none():
    assert PostgresManifestStore().get("0" * 64) is None


def test_full_roundtrip_through_postgres():
    blocks = PostgresBlockStore()
    manifests = PostgresManifestStore()
    payload = bytes(range(256)) * 10
    manifest, pairs = build_manifest("big.bin", payload, chunk_size=500)

    for cid, chunk in pairs:
        blocks.put(cid, chunk)
    m_cid = "f" * 64
    manifests.put(m_cid, manifest)

    restored = manifests.get(m_cid)
    assert restored == manifest
    assembled = b"".join(blocks.get(c) for c in restored.chunks)
    assert assembled == payload