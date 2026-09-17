from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    elevenlabs_api_key: str = ""
    elevenlabs_agent_id: str = ""
    elevenlabs_voice_id: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    public_backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173"
    demo_work_order_id: str = "WO-8841"
    demo_asset_id: str = "NSF-GDL-CR400"
    log_level: str = "INFO"

    @property
    def repo_root(self) -> Path:
        return Path(__file__).resolve().parents[2]

    @property
    def data_dir(self) -> Path:
        return self.repo_root / "data"

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()
