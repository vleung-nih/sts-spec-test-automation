"""Unit tests for caDSR HTTP Basic auth (no network)."""

from __future__ import annotations

import base64
from unittest.mock import MagicMock, patch

from sts_test_framework.client import APIClient
from sts_test_framework.config import cadsr_basic_auth


def _ok_urlopen(req, timeout=None, context=None):
    response = MagicMock()
    response.read.return_value = b'{"ok": true}'
    response.getcode.return_value = 200
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


def test_cadsr_basic_auth_both_set(monkeypatch):
    monkeypatch.setenv("CADSR_USERNAME", "test-user")
    monkeypatch.setenv("CADSR_PASSWORD", "test-pass")
    assert cadsr_basic_auth() == ("test-user", "test-pass")


def test_cadsr_basic_auth_missing_both(monkeypatch):
    monkeypatch.delenv("CADSR_USERNAME", raising=False)
    monkeypatch.delenv("CADSR_PASSWORD", raising=False)
    assert cadsr_basic_auth() is None


def test_cadsr_basic_auth_username_only(monkeypatch):
    monkeypatch.setenv("CADSR_USERNAME", "test-user")
    monkeypatch.delenv("CADSR_PASSWORD", raising=False)
    assert cadsr_basic_auth() is None


def test_cadsr_basic_auth_password_only(monkeypatch):
    monkeypatch.delenv("CADSR_USERNAME", raising=False)
    monkeypatch.setenv("CADSR_PASSWORD", "test-pass")
    assert cadsr_basic_auth() is None


def test_cadsr_basic_auth_blank_values(monkeypatch):
    monkeypatch.setenv("CADSR_USERNAME", "  ")
    monkeypatch.setenv("CADSR_PASSWORD", "test-pass")
    assert cadsr_basic_auth() is None


def test_get_sends_basic_authorization_header():
    captured = {}

    def fake_urlopen(req, timeout=None, context=None):
        captured["req"] = req
        return _ok_urlopen(req, timeout=timeout, context=context)

    client = APIClient("https://cadsrapi.example/api", auth=("test-user", "test-pass"))
    with patch("sts_test_framework.client.urlopen", side_effect=fake_urlopen):
        res = client.get("/DataElement/123")
    assert res.status_code == 200
    expected = "Basic " + base64.b64encode(b"test-user:test-pass").decode("ascii")
    assert captured["req"].get_header("Authorization") == expected
    assert captured["req"].unredirected_hdrs.get("Authorization") == expected
    assert "Authorization" not in captured["req"].headers


def test_get_omits_authorization_when_auth_unset():
    captured = {}

    def fake_urlopen(req, timeout=None, context=None):
        captured["req"] = req
        return _ok_urlopen(req, timeout=timeout, context=context)

    client = APIClient("https://sts-qa.example/v2")
    with patch("sts_test_framework.client.urlopen", side_effect=fake_urlopen):
        res = client.get("/models/")
    assert res.status_code == 200
    assert captured["req"].get_header("Authorization") is None
