from pathlib import Path


def load_system_prompt() -> str:
    return (Path(__file__).with_name("system_prompt.md")).read_text(encoding="utf-8")
