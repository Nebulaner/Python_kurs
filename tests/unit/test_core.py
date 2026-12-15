import hashlib

import pytest

from ipfs_node.core import (
    Manifest,
    assemble,
    build_manifest,
    chunk_bytes,
    cid_of,
    manifest_cid,
)


# ---------- chunk_bytes ----------

def test_chunk_exact_multiple():
    data = b"a" * 10
    chunks = chunk_bytes(data, 5)
    assert chunks == [b"a" * 5, b"a" * 5]


def test_chunk_with_remainder():
    data = b"abcdefg"
    chunks = chunk_bytes(data, 3)
    assert chunks == [b"abc", b"def", b"g"]


def test_chunk_single_small():
    assert chunk_bytes(b"hi", 1024) == [b"hi"]


def test_chunk_empty():
    assert chunk_bytes(b"", 1024) == []


def test_chunk_size_larger_than_data():
    data = b"xyz"
    assert chunk_bytes(data, 100) == [b"xyz"]


def test_chunk_invalid_size():
    with pytest.raises(ValueError):
        chunk_bytes(b"abc", 0)
    with pytest.raises(ValueError):
        chunk_bytes(b"abc", -1)


def test_chunk_roundtrip():
    data = bytes(range(256)) * 100  # 25600 байт
    chunks = chunk_bytes(data, 1000)
    assert b"".join(chunks) == data


# ---------- cid_of ----------

def test_cid_matches_sha256():
    data = b"hello ipfs"
    assert cid_of(data) == hashlib.sha256(data).hexdigest()


def test_cid_is_deterministic():
    assert cid_of(b"same") == cid_of(b"same")


def test_cid_changes_on_one_byte():
    assert cid_of(b"data") != cid_of(b"datb")


def test_cid_length():
    assert len(cid_of(b"x")) == 64


# ---------- build_manifest ----------

def test_build_manifest_structure():
    data = b"a" * 10
    manifest, blocks = build_manifest("f.bin", data, chunk_size=4)

    assert manifest.version == 1
    assert manifest.filename == "f.bin"
    assert manifest.size == 10
    assert manifest.chunk_size == 4
    assert manifest.chunks == [cid_of(b"aaaa"), cid_of(b"aaaa"), cid_of(b"aa")]
    assert [cid for cid, _ in blocks] == manifest.chunks
    assert b"".join(chunk for _, chunk in blocks) == data


def test_build_manifest_empty_file():
    manifest, blocks = build_manifest("empty.bin", b"", chunk_size=4)
    assert manifest.chunks == []
    assert blocks == []
    assert manifest.size == 0


def test_manifest_cid_is_stable_across_serialization():
    manifest, _ = build_manifest("f.bin", b"hello world", chunk_size=4)
    cid1 = manifest_cid(manifest)

    # прогнали через JSON туда-обратно — CID не изменился
    restored = Manifest.from_json(manifest.to_canonical_json())
    cid2 = manifest_cid(restored)

    assert cid1 == cid2


def test_manifest_cid_changes_with_filename():
    data = b"same content"
    m1, _ = build_manifest("a.bin", data, chunk_size=4)
    m2, _ = build_manifest("b.bin", data, chunk_size=4)
    assert manifest_cid(m1) != manifest_cid(m2)


def test_manifest_cid_changes_with_content():
    m1, _ = build_manifest("f.bin", b"aaaa", chunk_size=4)
    m2, _ = build_manifest("f.bin", b"aaab", chunk_size=4)
    assert manifest_cid(m1) != manifest_cid(m2)


# ---------- assemble ----------

def _storage_from_blocks(blocks: list[tuple[str, bytes]]) -> dict[str, bytes]:
    return {cid: chunk for cid, chunk in blocks}


def test_assemble_roundtrip():
    original = bytes(range(256)) * 50  # 12800 байт
    manifest, blocks = build_manifest("big.bin", original, chunk_size=1000)
    store = _storage_from_blocks(blocks)

    assembled = assemble(manifest, store.__getitem__)
    assert assembled == original


def test_assemble_respects_order():
    # Одинаковые по содержимому чанки не должны перепутаться,
    # а разные — идти строго в порядке манифеста.
    manifest, blocks = build_manifest("f.bin", b"AAAABBBB", chunk_size=4)
    store = _storage_from_blocks(blocks)
    assert assemble(manifest, store.__getitem__) == b"AAAABBBB"


def test_assemble_missing_block_raises():
    manifest, blocks = build_manifest("f.bin", b"AAAABBBB", chunk_size=4)
    store = _storage_from_blocks(blocks)
    del store[manifest.chunks[1]]

    with pytest.raises(KeyError):
        assemble(manifest, store.__getitem__)


def test_assemble_size_mismatch_raises():
    manifest, blocks = build_manifest("f.bin", b"AAAABBBB", chunk_size=4)
    store = _storage_from_blocks(blocks)
    # подменили блок на более короткий — размер не сойдётся
    store[manifest.chunks[0]] = b"AA"

    with pytest.raises(ValueError, match="assembled size"):
        assemble(manifest, store.__getitem__)