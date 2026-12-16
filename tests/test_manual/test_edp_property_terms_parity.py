"""
Manual EDP consume parity (``edp_property_terms_parity`` marker).

================================================================================
WHAT THIS IS (plain English)
================================================================================

TEST-500-01 steps 2–4: after a model property **consumes** an EDP (Enum term-ref
ingest), ``GET /model/.../property/.../terms`` and ``GET /edp/.../terms`` must
return the **same unique PV ``value`` set**.

Does **not** call Data Hub ``/terms/model-pvs/...`` (that route can prefer a
caDSR ``Term:`` list). Does **not** assert ``/edps/.../properties`` listing
(step 1 / confirm load). Stays valid if STS later prefers Enum over Term on
model-pvs, because property ``/terms`` already walks the property’s value_set.

================================================================================
WHERE THE DATA COMES FROM
================================================================================

- ``data/edp_property_terms_parity_cases.json`` — pinned model node/property plus
  EDP origin/id/version. ``model_version`` ``latest`` resolves via
  ``GET /model/{handle}/latest-version`` (TEST is a hyphenated prerelease).
- STS: session ``api_client`` — paginated property ``/terms`` and ``/edp/.../terms``.

================================================================================
HOW TO RUN
================================================================================

::

    pytest tests/test_manual/test_edp_property_terms_parity.py -m edp_property_terms_parity -v

Uses ``STS_BASE_URL`` (default QA). Version strings are **exact** MDB pins
(e.g. ``3.2`` not ``3.20``). A 404 on property ``/terms`` with a live
``/terms/count`` is often the STS 8h cache, not a missing consume.
"""
from __future__ import annotations

import json
import logging
from typing import Any

import pytest

from sts_test_framework.client import APIClient, full_url
from sts_test_framework.config import project_root
from sts_test_framework.edp_terms import (
    compare_unique_value_sets,
    edp_terms_path,
    format_unique_set_mismatch,
    latest_version_path,
    property_terms_path,
    pv_values_from_term_list,
)

logger = logging.getLogger(__name__)

_DATA_FILE = project_root() / "data" / "edp_property_terms_parity_cases.json"

_TERMS_PAGE_SIZE = 500
_TERMS_MAX_PAGES = 200

_NOT_CONSUMED_OR_CACHE_HINT = (
    "Property may not consume this EDP, or STS may still be serving a cached 404 "
    "(~8h TTL). Check the same path with /terms/count; a positive count with a "
    "404 on /terms is cache, not a missing consume."
)


def _load_cases() -> list[dict[str, Any]]:
    """Load consume-parity cases; skip the module if the JSON file is missing or empty."""
    if not _DATA_FILE.is_file():
        pytest.skip(f"Case data file not found: {_DATA_FILE}")
    with open(_DATA_FILE, encoding="utf-8") as f:
        payload = json.load(f)
    cases = payload.get("cases", [])
    if not cases:
        pytest.skip(f"No cases in {_DATA_FILE}")
    return cases


def _case_id(case: dict[str, Any]) -> str:
    """Stable pytest id, e.g. TEST-diagnosis-disease-CRDC0003-3.2."""
    return (
        f"{case['model_handle']}-{case['node_handle']}-{case['prop_handle']}-"
        f"{case['origin_id']}-{case['origin_version']}"
    )


def _resolve_model_version(
    api_client: APIClient,
    model_handle: str,
    model_version: str,
) -> str:
    """Return the pinned version, or GET /model/{handle}/latest-version when ``latest``."""
    if model_version != "latest":
        return model_version
    path = latest_version_path(model_handle)
    url = full_url(api_client, path)
    print(f"  STS latest-version GET: {url}")
    res = api_client.get(path)
    print(f"  STS latest-version HTTP: {res.status_code} in {res.duration:.3f}s")
    assert res.status_code == 200, (
        f"STS latest-version GET {url} expected 200, got {res.status_code}"
    )
    body = res.json()
    assert isinstance(body, dict), (
        f"STS latest-version {url}: expected JSON object, got {type(body).__name__}"
    )
    version = body.get("version")
    assert isinstance(version, str) and version.strip(), (
        f"STS latest-version {url}: missing non-empty string 'version'"
    )
    resolved = version.strip()
    print(f"  resolved model_version={resolved!r}")
    return resolved


def _fetch_all_term_values(
    api_client: APIClient,
    path: str,
    *,
    label: str,
) -> list[str]:
    """
    Paginate GET path with skip/limit until a short page or empty list.

    Collects Term.value strings. HTTP 404 fails with the cache/consume hint.
    """
    url = full_url(api_client, path)
    values: list[str] = []
    skip = 0
    pages = 0
    while pages < _TERMS_MAX_PAGES:
        params = {"limit": _TERMS_PAGE_SIZE, "skip": skip}
        page_url = full_url(api_client, path, params)
        print(f"  STS {label} GET: {page_url}")
        res = api_client.get(path, params=params)
        print(
            f"  STS {label} HTTP: {res.status_code} in {res.duration:.3f}s (skip={skip})"
        )
        if res.status_code == 404:
            pytest.fail(
                f"STS {label} GET {page_url} expected 200, got 404. "
                f"{_NOT_CONSUMED_OR_CACHE_HINT}"
            )
        assert res.status_code == 200, (
            f"STS {label} GET {page_url} expected 200, got {res.status_code}"
        )
        body = res.json()
        assert isinstance(body, list), (
            f"STS {label} {url}: expected JSON array, got {type(body).__name__}"
        )
        if not body:
            break
        page_values = pv_values_from_term_list(body)
        values.extend(page_values)
        if len(body) < _TERMS_PAGE_SIZE:
            break
        skip += _TERMS_PAGE_SIZE
        pages += 1
    else:
        pytest.fail(
            f"STS {label} GET {url}: exceeded {_TERMS_MAX_PAGES} pages "
            f"(page_size={_TERMS_PAGE_SIZE})"
        )
    print(f"  {label} rows={len(values)} unique={len(set(values))}")
    return values


@pytest.mark.edp_property_terms_parity
@pytest.mark.parametrize("case", _load_cases(), ids=_case_id)
def test_property_terms_unique_values_match_edp(
    api_client: APIClient, case: dict[str, Any]
):
    """
    Property /terms unique PV value set must equal /edp/.../terms (TEST-500-01 2–4).

    Steps per JSON case:
    1. Resolve model_version (pin or GET latest-version)
    2. Paginate GET /model/{m}/version/{v}/node/{n}/property/{p}/terms — Term.value
    3. Paginate GET /edp/{origin}/{id}/{version}/terms — Term.value
    4. Assert unique value sets are equal (ICD-O may repeat display labels)

    Does not call model-pvs or cde-pvs. Does not pin expected PV lists.
    """
    model_handle = str(case["model_handle"])
    node_handle = str(case["node_handle"])
    prop_handle = str(case["prop_handle"])
    origin_name = str(case["origin_name"])
    origin_id = str(case["origin_id"])
    origin_version = str(case["origin_version"])
    case_label = _case_id(case)

    print(f"\n--- EDP property terms parity: {case_label} ---")
    if case.get("description"):
        print(f"  Note: {case['description']}")

    # --- Step 1: resolve model version (TEST uses latest-version; CTDC is pinned) ---
    model_version = _resolve_model_version(
        api_client, model_handle, str(case["model_version"])
    )

    # --- Step 2: property /terms (has_value_set / Enum consume) ---
    prop_path = property_terms_path(
        model_handle, model_version, node_handle, prop_handle
    )
    prop_values = _fetch_all_term_values(
        api_client, prop_path, label="property /terms"
    )
    assert prop_values, (
        f"STS property /terms {full_url(api_client, prop_path)}: expected non-empty Term[]"
    )

    # --- Step 3: EDP catalog /edp/.../terms ---
    edp_path = edp_terms_path(origin_name, origin_id, origin_version)
    edp_values = _fetch_all_term_values(api_client, edp_path, label="/edp")
    assert edp_values, (
        f"STS /edp {full_url(api_client, edp_path)}: expected non-empty Term[]"
    )

    # --- Step 4: unique PV value sets must match ---
    cmp = compare_unique_value_sets(prop_values, edp_values)
    print(
        f"  unique sets: property /terms={len(cmp.left)}  /edp={len(cmp.right)}"
    )
    if not cmp.equal:
        pytest.fail(
            format_unique_set_mismatch("property /terms", "/edp", cmp, sample=20)
            + f"\n  case={case_label}"
        )
    print("  consume: property /terms unique values == /edp unique values OK")
    print(f"  PASS {case_label}\n")
    logger.info(
        "PASS edp_property_terms_parity %s prop_rows=%s edp_rows=%s unique=%s",
        case_label,
        len(prop_values),
        len(edp_values),
        len(cmp.left),
    )
