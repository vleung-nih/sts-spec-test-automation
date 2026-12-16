"""
STS environment defaults and bundled OpenAPI spec path (project root).

Single source of truth for ``STS_BASE_URL`` when unset, aligned with CLI and tests.
"""
from __future__ import annotations

import os
from pathlib import Path

DEFAULT_STS_BASE_URL = "https://sts-qa.cancer.gov/v2"
DEFAULT_CADSR_BASE_URL = "https://cadsrapi.cancer.gov/rad/NCIAPI/1.0/api"
DEFAULT_STS_EDP_ORIGIN_NAME = "caDSR"


def project_root() -> Path:
    """Project root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent.parent


def load_project_env(env_path: Path | None = None) -> Path | None:
    """
    Load KEY=VALUE lines from a ``.env`` file into ``os.environ``.

    Missing file is a no-op. Does not override keys already present in the
    environment (shell export / CI win). Optional surrounding quotes on values
    are stripped. ``export KEY=VALUE`` lines are accepted. ``env_path`` defaults
    to ``project_root() / ".env"``. Returns the path loaded, or None if missing.
    """
    path = project_root() / ".env" if env_path is None else env_path
    if not path.is_file():
        return None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key in os.environ:
            continue
        os.environ[key] = value
    return path


def sts_base_url() -> str:
    """STS API root including ``/v2`` (``STS_BASE_URL`` or :data:`DEFAULT_STS_BASE_URL`)."""
    return os.getenv("STS_BASE_URL", DEFAULT_STS_BASE_URL)


def sts_legacy_origin() -> str:
    """
    Origin URL for legacy (non-v2) STS routes such as ``/cde-pvs/{id}/{version}``.

    Derived from :func:`sts_base_url` by stripping a trailing ``/v2`` (after ``rstrip('/')``).
    Same host as v2; Data Hub historically called ``{origin}/cde-pvs/...?format=json``.
    If ``STS_BASE_URL`` does not end with ``/v2``, returns the URL unchanged (caller must
    ensure legacy paths exist on that host).
    """
    base = sts_base_url().rstrip("/")
    if base.endswith("/v2"):
        return base[: -len("/v2")]
    return base


def sts_edp_origin_name() -> str:
    """
    Origin (authority) for EDP discovery via ``GET /edps/{originName}``.

    Used by :func:`discover._discover_edp` to find a real EDP defining term for
    generated positive cases. Override with ``STS_EDP_ORIGIN_NAME`` (e.g. a custom
    CDE authority) when testing non-caDSR origins.
    """
    return os.getenv("STS_EDP_ORIGIN_NAME", DEFAULT_STS_EDP_ORIGIN_NAME)


def cadsr_base_url() -> str:
    """
    caDSR REST API root (no trailing path segment).

    Used for ``GET {base}/DataElement/{{publicId}}`` (``CADSR_BASE_URL`` or
    :data:`DEFAULT_CADSR_BASE_URL`).
    """
    return os.getenv("CADSR_BASE_URL", DEFAULT_CADSR_BASE_URL).rstrip("/")


def cadsr_basic_auth() -> tuple[str, str] | None:
    """
    HTTP Basic credentials for the caDSR REST API, or None if not fully set.

    Reads ``CADSR_USERNAME`` and ``CADSR_PASSWORD``. Both must be non-empty;
    a half-set (only one variable) is treated as missing so we never send a
    partial Authorization header. Values may come from the process environment
    or from repo-root ``.env`` (see load_project_env).
    """
    user = os.getenv("CADSR_USERNAME", "").strip()
    password = os.getenv("CADSR_PASSWORD", "").strip()
    if user and password:
        return user, password
    return None


def bundled_spec_path() -> Path:
    """Path to the bundled OpenAPI spec at the project root (sibling of ``src/``)."""
    return project_root() / "spec" / "v2-6-0.json"


load_project_env()
