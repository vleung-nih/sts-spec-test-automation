"""Unit tests for ``_fetch_all_term_values`` pagination (no network)."""

import pytest

from sts_test_framework.client import APIResponse
from tests.test_manual.test_edp_property_terms_parity import _fetch_all_term_values


class _FakeClient:
    """Queues APIResponse objects; ``base_url`` is only for full_url display."""

    def __init__(self, responses: list[APIResponse]):
        self.base_url = "https://sts-qa.example/v2"
        self._responses = list(responses)
        self.calls: list[tuple[str, dict | None]] = []

    def get(self, path: str, params: dict | None = None) -> APIResponse:
        self.calls.append((path, dict(params or {})))
        return self._responses.pop(0)


def _ok_page(values: list[str]) -> APIResponse:
    body = [{"value": v} for v in values]
    return APIResponse(200, "", body, 0.01)


def _not_found() -> APIResponse:
    return APIResponse(404, '{"detail":"Not found."}', {"detail": "Not found."}, 0.01)


def test_404_after_full_page_ends_pagination(monkeypatch):
    import tests.test_manual.test_edp_property_terms_parity as parity

    monkeypatch.setattr(parity, "_TERMS_PAGE_SIZE", 2)
    client = _FakeClient([_ok_page(["a", "b"]), _not_found()])
    values = _fetch_all_term_values(client, "/terms", label="prop")
    assert values == ["a", "b"]
    assert len(client.calls) == 2
    assert client.calls[1][1] == {"limit": 2, "skip": 2}


def test_first_page_404_still_fails():
    client = _FakeClient([_not_found()])
    with pytest.raises(pytest.fail.Exception, match="got 404"):
        _fetch_all_term_values(client, "/terms", label="prop")
    assert len(client.calls) == 1
    assert client.calls[0][1]["skip"] == 0
