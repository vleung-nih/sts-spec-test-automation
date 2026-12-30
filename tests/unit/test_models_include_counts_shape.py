"""
Unit tests for /models/ DATATEAM-378 shape helpers (no Hub, no OTP).

Flow: ModelInfo accepts null full_name and rejects counts; ModelWithCounts
requires integer counts >= 0; booleans and negatives fail.
"""
from tests.test_manual.test_models_include_counts import (
    catalog_keys,
    counts_shape_errors,
    model_item_shape_errors,
)


def _model_info(**extra):
    row = {
        "type": "Model",
        "handle": "CTDC",
        "version": "5.0.0",
        "nanoid": "DXdrz2",
        "name": "CTDC",
        "repository": None,
        "is_latest_version": True,
        "full_name": "Clinical and Translational Data Commons",
    }
    row.update(extra)
    return row


def test_model_info_accepts_null_full_name_without_counts():
    """Null full_name is valid ModelInfo; counts must be absent."""
    item = _model_info(full_name=None)
    assert model_item_shape_errors(item, expect_counts=False) == []


def test_model_info_rejects_missing_full_name():
    """Missing full_name key is a ModelInfo failure."""
    item = _model_info()
    del item["full_name"]
    errors = model_item_shape_errors(item, expect_counts=False)
    assert any("missing full_name" in e for e in errors)


def test_model_info_rejects_counts_when_not_requested():
    """Default / include_counts=false must not include a counts object."""
    item = _model_info(counts={"nodes": 1, "properties": 1, "relationships": 1})
    errors = model_item_shape_errors(item, expect_counts=False)
    assert any("counts must not be present" in e for e in errors)


def test_model_with_counts_accepts_zero_integers():
    """Zero is a valid count; missing counts fails when counts are required."""
    item = _model_info(counts={"nodes": 0, "properties": 0, "relationships": 0})
    assert model_item_shape_errors(item, expect_counts=True) == []
    item_no_counts = _model_info()
    errors = model_item_shape_errors(item_no_counts, expect_counts=True)
    assert any("missing counts" in e for e in errors)


def test_counts_reject_negative_and_bool():
    """Negative ints and bools are not valid CardCounts values."""
    assert any(">= 0" in e for e in counts_shape_errors({"nodes": -1, "properties": 0, "relationships": 0}))
    assert any("int" in e for e in counts_shape_errors({"nodes": True, "properties": 0, "relationships": 0}))


def test_catalog_keys_use_handle_and_version():
    """Catalog identity is the (handle, version) pair."""
    a = _model_info()
    b = _model_info(version="1.6.0", nanoid="other")
    assert catalog_keys([a, b]) == {("CTDC", "5.0.0"), ("CTDC", "1.6.0")}
