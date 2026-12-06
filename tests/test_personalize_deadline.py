"""
A hung LLM request must not stall the daily run (25 Nov: stuck 2+ hours).
"""
from __future__ import annotations

import importlib.util
import sys
import threading
import time
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

_spec = importlib.util.spec_from_file_location("personalize", ROOT / "scripts" / "personalize.py")
personalize = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(personalize)


def test_hung_request_is_abandoned_at_deadline(monkeypatch):
    release = threading.Event()
    monkeypatch.setattr(personalize.requests, "post", lambda *a, **k: release.wait(30))
    start = time.monotonic()
    with pytest.raises(requests.Timeout):
        personalize._post_with_deadline("http://x", {}, {}, deadline=0.3)
    assert time.monotonic() - start < 5
    release.set()


def test_fast_request_returns_response(monkeypatch):
    monkeypatch.setattr(personalize.requests, "post", lambda *a, **k: "resp")
    assert personalize._post_with_deadline("http://x", {}, {}, deadline=5) == "resp"


def test_request_error_is_raised_to_caller(monkeypatch):
    def boom(*a, **k):
        raise requests.ConnectionError("dns down")
    monkeypatch.setattr(personalize.requests, "post", boom)
    with pytest.raises(requests.ConnectionError):
        personalize._post_with_deadline("http://x", {}, {}, deadline=5)
