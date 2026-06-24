"""test/test_cache.py — Smoke tests for cache I/O."""
import json
import tempfile
from pathlib import Path

import pytest

from app.core.cache import atomic_write, safe_read, read_jsonl, append_jsonl


def test_atomic_write_and_read(tmp_path):
    f = tmp_path / "test.json"
    atomic_write(f, {"key": "value"})
    assert safe_read(f) == {"key": "value"}


def test_safe_read_missing(tmp_path):
    f = tmp_path / "missing.json"
    assert safe_read(f, "fallback") == "fallback"


def test_jsonl_roundtrip(tmp_path):
    f = tmp_path / "msgs.jsonl"
    append_jsonl(f, {"id": "abc", "type": "text"})
    append_jsonl(f, {"id": "def", "type": "media"})
    records = read_jsonl(f)
    assert len(records) == 2
    assert records[0]["id"] == "abc"
    assert records[1]["type"] == "media"
