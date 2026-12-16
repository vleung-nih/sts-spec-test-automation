"""Unit tests for EDP consume path builders and unique PV value-set compare (no network)."""
from urllib.parse import quote

from sts_test_framework.edp_terms import (
    compare_unique_value_sets,
    edp_terms_path,
    format_unique_set_mismatch,
    latest_version_path,
    property_terms_path,
    pv_values_from_term_list,
    unique_value_set,
)


def test_property_terms_path_quotes_handles():
    path = property_terms_path("TEST", "1.0.0-abc def", "diagnosis", "disease")
    assert path.startswith("/model/TEST/version/")
    assert "/node/diagnosis/property/disease/terms" in path
    assert quote("1.0.0-abc def", safe="") in path
    assert " " not in path


def test_edp_terms_path_quotes_origin_and_version():
    path = edp_terms_path("CRDC", "CRDC0003", "3.2")
    assert path == "/edp/CRDC/CRDC0003/3.2/terms"
    slashed = edp_terms_path("caDSR", "7572817", "2.0")
    assert slashed == "/edp/caDSR/7572817/2.0/terms"


def test_latest_version_path():
    assert latest_version_path("TEST") == "/model/TEST/latest-version"
    assert latest_version_path("CTDC") == "/model/CTDC/latest-version"


def test_pv_values_from_term_list_skips_non_dicts_and_missing_value():
    body = [
        {"value": "A", "handle": "h1"},
        {"handle": "no-value"},
        "skip-me",
        {"value": 3},
        None,
    ]
    assert pv_values_from_term_list(body) == ["A", "3"]
    assert pv_values_from_term_list({"value": "nope"}) == []
    assert pv_values_from_term_list(None) == []


def test_unique_value_set_collapses_duplicate_labels():
    values = ["Adenocarcinoma", "Adenocarcinoma", "Other"]
    assert unique_value_set(values) == {"Adenocarcinoma", "Other"}


def test_compare_unique_sets_equal_when_duplicates_differ():
    """ICD-O may repeat display labels; TEST-500-01 is unique-set equality."""
    left = ["A", "A", "B"]
    right = ["B", "A"]
    cmp = compare_unique_value_sets(left, right)
    assert cmp.equal
    assert cmp.only_left == set()
    assert cmp.only_right == set()


def test_compare_unique_sets_mismatch_diffs():
    left = ["A", "B", "C"]
    right = ["B", "C", "D"]
    cmp = compare_unique_value_sets(left, right)
    assert not cmp.equal
    assert cmp.only_left == {"A"}
    assert cmp.only_right == {"D"}
    msg = format_unique_set_mismatch("property /terms", "/edp", cmp, sample=20)
    assert "property /terms unique count=3" in msg
    assert "/edp unique count=3" in msg
    assert "'A'" in msg
    assert "'D'" in msg


def test_format_unique_set_mismatch_samples_long_diffs():
    left = [f"L{i}" for i in range(25)]
    right = [f"R{i}" for i in range(25)]
    cmp = compare_unique_value_sets(left, right)
    msg = format_unique_set_mismatch("left", "right", cmp, sample=5)
    assert "showing 5 of 25" in msg
    assert "L0" in msg
    assert "L24" not in msg
