from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from config import settings


def _path():
    folder = settings.data_dir / "conversations"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "sessions.jsonl"


def append_event(event: str, payload: dict[str, Any]) -> dict[str, Any]:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event,
        **payload,
    }
    path = _path()
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=True) + "\n")
    return record
