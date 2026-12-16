"""Configuration for the parser-agent module."""

import os
import sys
from pathlib import Path

_src = Path(__file__).resolve().parent.parent / "src"
if _src.is_dir() and str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

from sts_test_framework.config import load_project_env

load_project_env()

REPO_ROOT = Path(__file__).resolve().parent.parent

LOG_DIR = REPO_ROOT / "logs"
SUMMARY_DIR = REPO_ROOT / "reports" / "agent-summaries"

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")
AWS_REGION = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-1"))

BEDROCK_MODEL_ID = os.getenv(
    "BEDROCK_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0"
)

MAX_LOG_CHARS = 150_000
MAX_OUTPUT_TOKENS = 4096
