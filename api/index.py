"""Vercel serverless entrypoint for VidhyaVani AI."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("VV_DEV_SHOW_UNSIGNED", "1")

from backend.main import app  # noqa: E402, F401
