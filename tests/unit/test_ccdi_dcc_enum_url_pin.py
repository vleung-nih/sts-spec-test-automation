"""Pin CBIIT/ccdi-dcc-model Enum URLs from GitHub main to the STS version tag."""
from __future__ import annotations

import sys
from pathlib import Path

_TERM_VERIFY_DIR = Path(__file__).resolve().parents[2] / "tests" / "term_verify"
if str(_TERM_VERIFY_DIR) not in sys.path:
    sys.path.insert(0, str(_TERM_VERIFY_DIR))

from ccdi_dcc_term_verify import pin_ccdi_dcc_enum_url  # noqa: E402

MAIN_REFS = (
    "https://raw.githubusercontent.com/CBIIT/ccdi-dcc-model/"
    "refs/heads/main/model-desc/property_yamls/platform.yml"
)
MAIN_SHORT = (
    "https://raw.githubusercontent.com/CBIIT/ccdi-dcc-model/"
    "main/model-desc/property_yamls/platform.yml"
)
TAGGED = (
    "https://raw.githubusercontent.com/CBIIT/ccdi-dcc-model/"
    "2.2.0/model-desc/property_yamls/platform.yml"
)


def test_pin_refs_heads_main_to_sts_version() -> None:
    assert pin_ccdi_dcc_enum_url(MAIN_REFS, "2.2.0") == TAGGED


def test_pin_bare_main_to_sts_version() -> None:
    assert pin_ccdi_dcc_enum_url(MAIN_SHORT, "2.2.0") == TAGGED


def test_pin_leaves_already_tagged_url() -> None:
    assert pin_ccdi_dcc_enum_url(TAGGED, "2.2.0") == TAGGED


def test_pin_without_ref_is_noop() -> None:
    assert pin_ccdi_dcc_enum_url(MAIN_REFS, None) == MAIN_REFS
    assert pin_ccdi_dcc_enum_url(MAIN_REFS, "") == MAIN_REFS
