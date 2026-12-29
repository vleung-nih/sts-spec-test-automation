"""
Manual STS-only check: official PV ``value`` names must not appear in **another** PV's
``synonyms`` (DATATEAM-872 / NCIm hub bleed).

================================================================================
WHAT THIS GUARDS
================================================================================

STS ``cde-pvs`` and ``model-pvs`` return each permissible value as::

    {"value": "Male", "ncit_concept_code": "C20197", "synonyms": ["M", "Female", ...]}

``value`` is the official string Hub validates against. ``synonyms`` are **not**
from live caDSR designations. STS dumps every term sitting on that PV's NCIt
code's **NCIm concept hub** in Neo4j.

DATATEAM-872: Male's ``synonyms`` list Female (and vice versa) because those
NCIt codes share one hub. This test does **not** compare synonym lists to
caDSR or EVS. It only checks: no official PV name of **this CDE** may appear
on a **different** PV's synonym list.

A PV may list its own ``value`` in ``synonyms`` (STS often does). That is OK.

Pinned cases (``data/cadsr_synonym_bleed_cases.json``):

- 7572817 v3 / CTDC ``sex`` — fails today (the bug). Passes when 872 is fixed;
  do not edit the JSON for that.
- 2192199 v1 / CTDC ``race`` — clean control; must pass now.

================================================================================
FLOW
================================================================================

1. Load JSON cases (CDE id/version; optional model/property for model-pvs).
2. GET ``/terms/cde-pvs/{id}/{version}/pvs`` (CDE list, no model).
3. Collect official ``value`` strings. For each row, fail if ``synonyms``
   contains another official value (casefold: ``Female`` vs ``female``).
4. If the case pins ``model`` + ``model_version`` + ``property``, repeat on
   ``GET /terms/model-pvs/{model}/{property}?version=`` (same hop, Hub's URL).

No caDSR credentials. No EVS. ``STS_BASE_URL`` only (default QA).

::

    pytest tests/test_manual/test_cadsr_synonym_bleed.py -m cadsr_synonym_bleed -v
"""
from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote

import pytest

from sts_test_framework.client import APIClient, full_url
from sts_test_framework.config import project_root

_DATA_FILE = project_root() / "data" / "cadsr_synonym_bleed_cases.json"


def _load_cases() -> list[dict[str, Any]]:
    """Read pinned CDE rows. Skip collection if the file is missing or empty."""
    if not _DATA_FILE.is_file():
        pytest.skip(f"Case data file not found: {_DATA_FILE}")
    with open(_DATA_FILE, encoding="utf-8") as f:
        payload = json.load(f)
    cases = payload.get("cases", [])
    if not cases:
        pytest.skip(f"No cases in {_DATA_FILE}")
    return cases


def _case_id(case: dict[str, Any]) -> str:
    """Pytest id, e.g. 7572817-3-sex, so -k sex / -k race selects a row."""
    cde = str(case.get("cde_id", "x"))
    ver = str(case.get("cde_version", "x"))
    prop = case.get("property")
    if prop:
        return f"{cde}-{ver}-{prop}"
    return f"{cde}-{ver}"


def _sts_permissible_values_from_list_body(body: Any) -> list[dict[str, Any]]:
    """
    First JSON array element's ``permissibleValues``.

    Both cde-pvs and model-pvs return ``[{ ..., permissibleValues: [...] }]``.
    We only read that first wrapper (same as the other CDE manuals).
    """
    if not isinstance(body, list) or len(body) == 0:
        return []
    first = body[0]
    if not isinstance(first, dict):
        return []
    pvs = first.get("permissibleValues", [])
    return pvs if isinstance(pvs, list) else []


def _bleed_pairs(pvs: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """
    Return (this_pv_value, other_official_value) when a synonym matches
    another official PV name.

    Example fail: ('Male', 'Female') — Male's synonyms listed Female.
    Empty list means no cross-PV bleed.

    Casefold so STS ``female`` still matches official ``Female``.
    Own-value in synonyms is skipped (not bleed).
    """
    # Official names for this CDE/property response (the Hub pass/fail list).
    official: list[str] = []
    for row in pvs:
        if not isinstance(row, dict):
            continue
        val = row.get("value")
        if val is not None and str(val).strip():
            official.append(str(val))
    # Map casefold -> original spelling so fail messages keep "Female" not "female".
    folded_to_canonical = {v.casefold(): v for v in official}

    pairs: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for row in pvs:
        if not isinstance(row, dict):
            continue
        own = row.get("value")
        if own is None:
            continue
        own_s = str(own)
        own_fold = own_s.casefold()
        syns = row.get("synonyms")
        if not isinstance(syns, list):
            continue
        for syn in syns:
            if syn is None:
                continue
            syn_fold = str(syn).casefold()
            # Own name in synonyms is expected; only *other* official names are bleed.
            if syn_fold == own_fold:
                continue
            if syn_fold in folded_to_canonical:
                other = folded_to_canonical[syn_fold]
                key = (own_s, other)
                if key not in seen:
                    seen.add(key)
                    pairs.append(key)
    return pairs


def _assert_no_official_pv_synonym_bleed(
    pvs: list[dict[str, Any]],
    endpoint_label: str,
    case_label: str,
) -> None:
    """Fail the test if any official PV name leaked onto another PV's synonyms."""
    assert pvs, f"{endpoint_label} ({case_label}): expected non-empty permissibleValues"
    pairs = _bleed_pairs(pvs)
    if not pairs:
        print(f"  {endpoint_label}: no official PV names in other PVs' synonyms OK")
        return
    detail = ", ".join(f"{own!r} synonyms contain {other!r}" for own, other in pairs)
    print(f"  {endpoint_label}: bleed {detail}")
    pytest.fail(
        f"{endpoint_label} ({case_label}): official PV names bled into other "
        f"PVs' synonyms: {detail}"
    )


def _model_pvs_binding(case: dict[str, Any]) -> tuple[str, str, str] | None:
    """model-pvs URL pieces, or None if the JSON row is CDE-only."""
    model = case.get("model")
    version = case.get("model_version")
    prop = case.get("property")
    if model and version and prop:
        return str(model), str(version), str(prop)
    return None


@pytest.mark.cadsr_synonym_bleed
@pytest.mark.parametrize("case", _load_cases(), ids=_case_id)
def test_official_pv_names_absent_from_other_synonyms(
    api_client: APIClient,
    case: dict[str, Any],
):
    """Guards DATATEAM-872: STS synonyms must not attach another official PV name."""
    cde_id = str(case["cde_id"])
    cde_version = str(case["cde_version"])
    case_label = _case_id(case)

    print(f"\n--- official PV names absent from other synonyms: {case_label} ---")
    print(f"  Pinned CDE {cde_id} @ {cde_version}")
    if case.get("description"):
        print(f"  Note: {case['description']}")

    # 1. CDE list (no model): /terms/cde-pvs/{id}/{version}/pvs
    cde_path = (
        f"/terms/cde-pvs/{quote(cde_id, safe='')}/{quote(cde_version, safe='')}/pvs"
    )
    cde_url = full_url(api_client, cde_path)
    print(f"  STS cde-pvs GET: {cde_url}")
    cde_res = api_client.get(cde_path)
    print(f"  STS cde-pvs HTTP: {cde_res.status_code} in {cde_res.duration:.3f}s")
    assert cde_res.status_code == 200, (
        f"STS cde-pvs GET {cde_url} expected 200, got {cde_res.status_code}"
    )
    # First wrapper's permissibleValues: each row is value + ncit + synonyms[].
    cde_pvs = _sts_permissible_values_from_list_body(cde_res.json())
    print(f"  Verify cde-pvs: {len(cde_pvs)} permissibleValues row(s)")
    # Fail if e.g. Male.synonyms contains Female (another official value of this CDE).
    _assert_no_official_pv_synonym_bleed(cde_pvs, "cde-pvs", case_label)

    # 2. Same check on Hub's URL when the JSON pins a model property.
    #    Same NCIm hop as cde-pvs; catches mix on /terms/model-pvs/CTDC/sex too.
    binding = _model_pvs_binding(case)
    if binding is None:
        print("  model-pvs: skipped (no model/model_version/property)")
        return
    model, model_version, prop = binding
    mp_path = f"/terms/model-pvs/{quote(model, safe='')}/{quote(prop, safe='')}"
    mp_url = full_url(api_client, mp_path, {"version": model_version})
    print(f"  STS model-pvs GET: {mp_url}")
    mp_res = api_client.get(mp_path, params={"version": model_version})
    print(f"  STS model-pvs HTTP: {mp_res.status_code} in {mp_res.duration:.3f}s")
    assert mp_res.status_code == 200, (
        f"STS model-pvs GET {mp_url} expected 200, got {mp_res.status_code}"
    )
    mp_pvs = _sts_permissible_values_from_list_body(mp_res.json())
    print(f"  Verify model-pvs: {len(mp_pvs)} permissibleValues row(s)")
    _assert_no_official_pv_synonym_bleed(mp_pvs, "model-pvs", case_label)
