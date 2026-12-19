"""Typed environment configuration and safety budget validation."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_env: Literal["local", "test", "ci", "demo"] = "local"
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    app_version: str = "0.1.0"
    git_commit: str | None = None
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    # Database connection boundaries (never pass writer DSN to API)
    custodian_meta_dsn: SecretStr | None = None
    logiflow_reader_dsn: SecretStr | None = None

    # Provider configuration (Gemini Developer API)
    provider_mode: Literal["live", "mock"] = "mock"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-helium"
    prompt_version: str = "v1"

    # Provider budget & safety caps (Phase 00 §G4 / §N2)
    gemini_rpm_cap: int = Field(default=5, ge=1, le=600)
    gemini_tpm_cap: int = Field(default=50000, ge=1000, le=2000000)
    # Conservative 12-request daily default until account-specific quota is confirmed.
    gemini_daily_cap: int = Field(default=12, ge=1, le=10000)
    max_context_tokens: int = Field(default=10000, ge=500, le=128000)
    max_output_tokens: int = Field(default=2000, ge=128, le=8192)
    job_timeout_sec: int = Field(default=90, ge=10, le=300)
    job_max_requests: int = Field(default=8, ge=1, le=20)
    job_max_tools: int = Field(default=12, ge=1, le=30)
    job_max_concurrent: int = Field(default=1, ge=1, le=1)
    job_max_queue: int = Field(default=3, ge=1, le=20)
    provider_request_timeout_sec: float = Field(default=20.0, ge=1.0, le=60.0)
    provider_max_retries: int = Field(default=1, ge=0, le=3)

    # Tool & query limits (for Phase 03+)
    tool_sql_timeout_ms: int = Field(default=2000, ge=100, le=10000)
    tool_max_rows: int = Field(default=200, ge=1, le=500)
    tool_max_window_min: int = Field(default=30, ge=1, le=120)

    # Detector config (for Phase 03+)
    detect_window_count: int = Field(default=12, ge=4, le=60)
    detect_mad_z: float = Field(default=4.0, ge=2.0, le=10.0)
    detect_poll_sec: int = Field(default=5, ge=1, le=60)

    # Optional P1 replay gate (disabled in Phase 01)
    replay_enabled: bool = False

    # Optional operator token (remote/hosted only)
    operator_token: SecretStr | None = None

    @field_validator("gemini_model")
    @classmethod
    def validate_model_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or any(ch.isspace() for ch in cleaned):
            raise ValueError("gemini_model must be a non-empty identifier without whitespace")
        return cleaned

    @model_validator(mode="after")
    def validate_safety_invariants(self) -> Settings:
        if self.provider_request_timeout_sec > self.job_timeout_sec:
            raise ValueError("provider_request_timeout_sec cannot exceed job_timeout_sec")
        if self.app_env == "demo" and self.provider_mode == "mock":
            raise ValueError("provider_mode='mock' is disallowed in demo environment")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        if "*" in origins:
            raise ValueError("Wildcard CORS origin '*' is prohibited")
        return origins

    @property
    def provider_configured(self) -> bool:
        if self.provider_mode == "mock":
            return True
        if self.gemini_api_key is None:
            return False
        raw = self.gemini_api_key.get_secret_value().strip()
        return bool(raw) and not raw.startswith("replace_with_")

    def config_hash(self) -> str:
        """Deterministic SHA-256 hash of non-secret operational configuration."""
        snapshot = {
            "provider_mode": self.provider_mode,
            "gemini_model": self.gemini_model,
            "prompt_version": self.prompt_version,
            "gemini_rpm_cap": self.gemini_rpm_cap,
            "gemini_tpm_cap": self.gemini_tpm_cap,
            "gemini_daily_cap": self.gemini_daily_cap,
            "max_context_tokens": self.max_context_tokens,
            "max_output_tokens": self.max_output_tokens,
            "job_timeout_sec": self.job_timeout_sec,
            "job_max_requests": self.job_max_requests,
            "job_max_tools": self.job_max_tools,
            "tool_sql_timeout_ms": self.tool_sql_timeout_ms,
            "tool_max_rows": self.tool_max_rows,
            "tool_max_window_min": self.tool_max_window_min,
            "detect_window_count": self.detect_window_count,
            "detect_mad_z": self.detect_mad_z,
        }
        canonical = json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings()
