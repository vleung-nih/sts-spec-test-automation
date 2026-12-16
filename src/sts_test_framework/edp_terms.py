"""
Path builders and PV ``value`` helpers for EDP consume parity.

Used by the manual TEST-500-01 steps 2–4 check: unique Term ``value`` set on
model property ``/terms`` vs ``GET /edp/{origin}/{id}/{ver}/terms``.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote


def property_terms_path(
    model_handle: str,
    model_version: str,
    node_handle: str,
    prop_handle: str,
) -> str:
    """Relative v2 path: /model/{m}/version/{v}/node/{n}/property/{p}/terms."""
    return (
        f"/model/{quote(model_handle, safe='')}/version/{quote(model_version, safe='')}"
        f"/node/{quote(node_handle, safe='')}/property/{quote(prop_handle, safe='')}/terms"
    )


def edp_terms_path(origin_name: str, origin_id: str, origin_version: str) -> str:
    """Relative v2 path: /edp/{origin}/{id}/{version}/terms."""
    return (
        f"/edp/{quote(origin_name, safe='')}/{quote(origin_id, safe='')}/"
        f"{quote(origin_version, safe='')}/terms"
    )


def latest_version_path(model_handle: str) -> str:
    """Relative v2 path: /model/{handle}/latest-version."""
    return f"/model/{quote(model_handle, safe='')}/latest-version"


def pv_values_from_term_list(body: object) -> list[str]:
    """Pull human-readable PV labels from Term[] (each item's ``value`` field only)."""
    if not isinstance(body, list):
        return []
    out: list[str] = []
    for item in body:
        if isinstance(item, dict):
            val = item.get("value")
            if val is not None:
                out.append(str(val))
    return out


def unique_value_set(values: list[str]) -> set[str]:
    """Unique PV labels. Duplicate display strings collapse to one entry."""
    return set(values)


@dataclass(frozen=True)
class UniqueSetCompare:
    """Unique-set compare of two PV label lists (TEST-500-01 set equality)."""

    left: frozenset[str]
    right: frozenset[str]

    @property
    def equal(self) -> bool:
        return self.left == self.right

    @property
    def only_left(self) -> set[str]:
        return set(self.left - self.right)

    @property
    def only_right(self) -> set[str]:
        return set(self.right - self.left)


def compare_unique_value_sets(
    left_values: list[str],
    right_values: list[str],
) -> UniqueSetCompare:
    """Compare unique ``value`` sets; duplicates on either side do not change the result."""
    return UniqueSetCompare(frozenset(left_values), frozenset(right_values))


def format_unique_set_mismatch(
    left_label: str,
    right_label: str,
    cmp: UniqueSetCompare,
    *,
    sample: int = 20,
) -> str:
    """Human-readable mismatch: counts plus a small only-left / only-right sample."""
    only_left = sorted(cmp.only_left)
    only_right = sorted(cmp.only_right)
    left_extra = only_left[:sample]
    right_extra = only_right[:sample]
    left_more = f" (showing {sample} of {len(only_left)})" if len(only_left) > sample else ""
    right_more = f" (showing {sample} of {len(only_right)})" if len(only_right) > sample else ""
    return (
        f"unique PV value set mismatch: {left_label} vs {right_label}\n"
        f"  {left_label} unique count={len(cmp.left)}  {right_label} unique count={len(cmp.right)}\n"
        f"  {left_label}-only{left_more}: {left_extra!r}\n"
        f"  {right_label}-only{right_more}: {right_extra!r}"
    )
