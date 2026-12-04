"""`uvicorn app.main:app --reload`, run from `backend/`.

`src` is put on `sys.path` here, so uvicorn does not need `--app-dir` and the
import string matches the one in the operations docs.
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from nou.main import app, create_app  # noqa: E402

__all__ = ["app", "create_app"]
