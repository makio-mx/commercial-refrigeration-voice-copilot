#!/usr/bin/env python3
"""Restore mutable demo state to the committed Hussmann VRM fixture.

Deletes the runtime work-order file and the runtime visit log. The next tool
call reloads data/work_orders/sample_work_orders.json. That seed file is not
modified.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))

from tools.store import reset_runtime_visit_log, reset_runtime_work_orders  # noqa: E402


def main() -> int:
    removed = reset_runtime_work_orders()
    log_removed = reset_runtime_visit_log()
    if removed:
        print("Removed runtime work orders. Next load uses the committed WO-8841 seed.")
    else:
        print("No runtime work orders file. Demo already uses the committed seed.")
    if log_removed:
        print("Removed runtime visit log.")
    else:
        print("No runtime visit log.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
