from __future__ import annotations

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[2]
RETIRED_ASSET_IDS = frozenset({"NSF-GDL-CR400"})
DEFAULT_DEMO_ASSET_ID = "NSF-GDL-VRM-01"
DEFAULT_DEMO_WORK_ORDER_ID = "WO-8841"


def is_retired_asset_id(asset_id: str | None) -> bool:
    if not asset_id:
        return False
    compact = asset_id.upper().replace("-", "").replace("_", "")
    return asset_id in RETIRED_ASSET_IDS or "CR400" in compact


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_REPO_ROOT / ".env", extra="ignore")

    elevenlabs_api_key: str = ""
    elevenlabs_agent_id: str = ""
    elevenlabs_voice_id: str = "EXAVITQu4vr4xnSDxMaL"
    elevenlabs_kb_folder_name: str = "commercial-refrigeration-mvp"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    public_backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:8000"
    demo_work_order_id: str = DEFAULT_DEMO_WORK_ORDER_ID
    demo_asset_id: str = DEFAULT_DEMO_ASSET_ID
    log_level: str = "INFO"

    @field_validator("demo_asset_id")
    @classmethod
    def drop_retired_demo_asset_id(cls, value: str) -> str:
        if is_retired_asset_id(value):
            return DEFAULT_DEMO_ASSET_ID
        return value or DEFAULT_DEMO_ASSET_ID

    @property
    def repo_root(self) -> Path:
        return _REPO_ROOT

    @property
    def data_dir(self) -> Path:
        return self.repo_root / "data"

    @property
    def web_dir(self) -> Path:
        return self.repo_root / "app" / "web"

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()
