from pathlib import Path

from config import settings


def load_system_prompt() -> str:
    canonical = settings.repo_root / "config" / "agent" / "system_prompt.md"
    if canonical.exists():
        return canonical.read_text(encoding="utf-8")
    return (Path(__file__).with_name("system_prompt.md")).read_text(encoding="utf-8")
