"""Unit tests for ``load_project_env`` (no network)."""

import os
from pathlib import Path

from sts_test_framework.config import load_project_env

_TEST_KEY = "STS_TEST_DOTENV_KEY"


def test_missing_file_is_noop(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(_TEST_KEY, raising=False)
    missing = tmp_path / "no-such.env"
    assert load_project_env(missing) is None
    assert _TEST_KEY not in os.environ


def test_loads_key_when_unset(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(_TEST_KEY, raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text(f"# comment\n{_TEST_KEY}=from-file\n", encoding="utf-8")
    assert load_project_env(env_file) == env_file
    assert os.environ[_TEST_KEY] == "from-file"
    monkeypatch.delenv(_TEST_KEY, raising=False)


def test_does_not_override_existing(tmp_path: Path, monkeypatch):
    monkeypatch.setenv(_TEST_KEY, "keep-me")
    env_file = tmp_path / ".env"
    env_file.write_text(f"{_TEST_KEY}=from-file\n", encoding="utf-8")
    assert load_project_env(env_file) == env_file
    assert os.environ[_TEST_KEY] == "keep-me"


def test_strips_quotes_and_export_prefix(tmp_path: Path, monkeypatch):
    key_q = "STS_TEST_DOTENV_QUOTED"
    key_e = "STS_TEST_DOTENV_EXPORT"
    monkeypatch.delenv(key_q, raising=False)
    monkeypatch.delenv(key_e, raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text(
        f'{key_q}="quoted-value"\nexport {key_e}=exported\n',
        encoding="utf-8",
    )
    load_project_env(env_file)
    assert os.environ[key_q] == "quoted-value"
    assert os.environ[key_e] == "exported"
    monkeypatch.delenv(key_q, raising=False)
    monkeypatch.delenv(key_e, raising=False)
