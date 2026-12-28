"""Typed environment configuration and safety budget validation."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from custodian.agent.credentials import GeminiCredential, GrokCredential, GroqCredential
from custodian.agent.providers import (
    ALLOWED_GROQ_BASE_URLS,
    ALLOWED_XAI_BASE_URLS,
    LiveProviderId,
)


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        hide_input_in_errors=True,
    )

    # Application
    app_env: Literal["local", "test", "ci", "demo"] = "local"
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    app_version: str = "0.1.0"
    git_commit: str | None = None
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    portable_import_token: SecretStr | None = None

    # Match the simulator's operating bounds for honest read-only status reporting.
    sim_generation_enabled: bool = True
    source_max_rows: int = Field(default=2_000_000, ge=1, le=2_000_000)
    source_max_storage_bytes: int = Field(
        default=4_000_000_000, gt=64 * 1024 * 1024, le=4_000_000_000
    )

    # Database connection boundaries (never pass writer DSN to API)
    custodian_meta_dsn: SecretStr | None = None
    logiflow_reader_dsn: SecretStr | None = None

    # Provider selection and fallback policy (fallback disabled by default)
    provider_mode: Literal["live", "mock"] = "mock"
    default_provider: LiveProviderId = "gemini"
    provider_fallback_enabled: bool = False
    provider_fallback_provider: LiveProviderId | None = None
    prompt_version: str = "v1"

    # Google Gemini Developer API (API service only, NEVER expose to frontend/CI)
    gemini_api_key: SecretStr | None = None
    # Loaded only by an explicit local owner credential selection. Never mapped to API Compose.
    gemini_alternative_api_key: SecretStr | None = None
    gemini_credential_profiles: list[GeminiCredential] = Field(default_factory=list, max_length=64)
    gemini_model: str = "gemini-helium"

    # Gemini budget & safety caps (Phase 00 §G4 / §N2)
    gemini_rpm_cap: int = Field(default=5, ge=1, le=600)
    gemini_tpm_cap: int = Field(default=50000, ge=1000, le=2000000)
    # Conservative 12-request daily default until account-specific quota is confirmed.
    gemini_daily_cap: int = Field(default=12, ge=1, le=30)
    gemini_demo_reserve: int = Field(default=3, ge=1, le=12)

    # xAI Grok API (API service only, NEVER expose to frontend/CI)
    xai_api_key: SecretStr | None = None
    xai_credential_profiles: list[GrokCredential] = Field(default_factory=list, max_length=64)
    xai_base_url: str = "https://api.x.ai/v1"
    # Selected default: grok-4.3 (1M context, configurable reasoning including none/low,
    # guaranteed structured outputs & strict tool schemas, $1.25/$0.20/$2.50 per 1M tokens).
    xai_model: str = "grok-4.3"
    xai_reasoning_effort: Literal["none", "low", "medium", "high", "xhigh"] = "low"
    xai_rpm_cap: int = Field(default=5, ge=1, le=600)
    xai_tpm_cap: int = Field(default=50000, ge=1000, le=2000000)
    xai_daily_cap: int = Field(default=12, ge=1, le=10000)
    xai_demo_reserve: int = Field(default=3, ge=1, le=12)
    # Paid consumption guard: xAI API requires prepaid credits; never spend without opt-in.
    xai_paid_authorized: bool = False
    xai_max_spend_usd_per_job: float = Field(default=0.25, gt=0.0, le=2.0)

    # GroqCloud API (console.groq.com; free-tier secondary provider, NEVER expose to frontend/CI)
    groq_api_key: SecretStr | None = None
    groq_org_id: str | None = None
    groq_credential_profiles: list[GroqCredential] = Field(default_factory=list, max_length=64)
    groq_base_url: str = "https://api.groq.com/openai/v1"
    # Selected default: openai/gpt-oss-120b (production model, 131K ctx, tool use, free tier).
    groq_model: str = "openai/gpt-oss-120b"
    groq_reasoning_effort: Literal["none", "low", "medium", "high"] = "low"
    groq_response_format: Literal["json_object", "json_schema"] = "json_schema"
    # Conservative org caps; official free-tier table shows 30 RPM, 1K RPD, 8K TPM, 200K TPD.
    groq_rpm_cap: int = Field(default=5, ge=1, le=600)
    groq_tpm_cap: int = Field(default=8000, ge=1000, le=2000000)
    groq_tpd_cap: int = Field(default=200000, ge=1000, le=10000000)
    groq_daily_cap: int = Field(default=12, ge=1, le=10000)
    groq_demo_reserve: int = Field(default=3, ge=1, le=12)
    hosted_groq_qualification: bool = False
    hosted_groq_operation_limit: int = Field(default=7, ge=7, le=16)

    # Global combined investigation budget & safety caps (apply across BOTH providers combined)
    max_context_tokens: int = Field(default=24000, ge=500, le=24000)
    max_output_tokens: int = Field(default=2000, ge=128, le=2000)
    synthesis_max_output_tokens: int = Field(default=4096, ge=128, le=4096)
    job_timeout_sec: int = Field(default=300, ge=10, le=300)
    job_max_requests: int = Field(default=8, ge=1, le=8)
    job_max_tools: int = Field(default=12, ge=1, le=12)
    job_max_concurrent: int = Field(default=1, ge=1, le=1)
    job_max_queue: int = Field(default=3, ge=1, le=3)
    provider_request_timeout_sec: float = Field(default=60.0, ge=1.0, le=60.0)
    provider_max_retries: int = Field(default=1, ge=0, le=1)
    investigation_enabled: bool = False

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

    @field_validator("provider_fallback_provider", mode="before")
    @classmethod
    def normalize_empty_fallback_provider(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("gemini_model", "xai_model", "groq_model")
    @classmethod
    def validate_model_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or any(ch.isspace() for ch in cleaned):
            raise ValueError("model identifier must be non-empty without whitespace")
        return cleaned

    @field_validator("groq_base_url")
    @classmethod
    def validate_groq_base_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if cleaned not in ALLOWED_GROQ_BASE_URLS:
            raise ValueError("groq_base_url must be the approved official Groq HTTPS endpoint")
        return cleaned

    @field_validator("groq_org_id", mode="before")
    @classmethod
    def normalize_empty_groq_org(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("xai_base_url")
    @classmethod
    def validate_xai_base_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if cleaned not in ALLOWED_XAI_BASE_URLS:
            raise ValueError("xai_base_url must be an approved official xAI HTTPS endpoint")
        return cleaned

    @model_validator(mode="after")
    def validate_safety_invariants(self) -> Settings:
        names = [profile.name for profile in self.gemini_credential_profiles]
        if len(names) != len(set(names)) or set(names) & {"default", "alternative"}:
            raise ValueError("duplicate_or_reserved_credential_profile")
        xai_names = [profile.name for profile in self.xai_credential_profiles]
        if len(xai_names) != len(set(xai_names)) or "default" in xai_names:
            raise ValueError("duplicate_or_reserved_xai_credential_profile")
        groq_names = [profile.name for profile in self.groq_credential_profiles]
        if len(groq_names) != len(set(groq_names)) or "default" in groq_names:
            raise ValueError("duplicate_or_reserved_groq_credential_profile")
        if self.gemini_rpm_cap > 5 or self.gemini_tpm_cap > 50000:
            raise ValueError("Unverified quotas cannot exceed conservative application caps")
        if self.xai_daily_cap > 12 or self.xai_rpm_cap > 5 or self.xai_tpm_cap > 50000:
            raise ValueError("Unverified xAI quotas cannot exceed conservative application caps")
        if self.groq_daily_cap > 12 or self.groq_rpm_cap > 5 or self.groq_tpm_cap > 50000:
            raise ValueError("Unverified Groq quotas cannot exceed conservative application caps")
        if self.gemini_demo_reserve >= self.gemini_daily_cap:
            raise ValueError("Demo reserve must leave an investigation allowance")
        if self.xai_demo_reserve >= self.xai_daily_cap:
            raise ValueError("xAI demo reserve must leave an investigation allowance")
        if self.groq_demo_reserve >= self.groq_daily_cap:
            raise ValueError("Groq demo reserve must leave an investigation allowance")
        if self.provider_fallback_enabled:
            if self.provider_fallback_provider is None:
                raise ValueError(
                    "provider_fallback_provider must be set when provider_fallback_enabled=true"
                )
            if self.provider_fallback_provider == self.default_provider:
                raise ValueError("provider_fallback_provider must differ from default_provider")
        if self.investigation_enabled and self.provider_mode != "live":
            raise ValueError("Automatic investigations require an explicitly enabled live provider")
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

    def model_for_provider(self, provider_id: LiveProviderId) -> str:
        if provider_id == "grok":
            return self.xai_model
        if provider_id == "groq":
            return self.groq_model
        return self.gemini_model

    def provider_caps(self, provider_id: LiveProviderId) -> dict[str, int]:
        if provider_id == "grok":
            return {
                "rpm_cap": self.xai_rpm_cap,
                "tpm_cap": self.xai_tpm_cap,
                "daily_cap": self.xai_daily_cap,
                "demo_reserve": self.xai_demo_reserve,
            }
        if provider_id == "groq":
            return {
                "rpm_cap": self.groq_rpm_cap,
                "tpm_cap": self.groq_tpm_cap,
                "daily_cap": self.groq_daily_cap,
                "demo_reserve": self.groq_demo_reserve,
            }
        return {
            "rpm_cap": self.gemini_rpm_cap,
            "tpm_cap": self.gemini_tpm_cap,
            "daily_cap": self.gemini_daily_cap,
            "demo_reserve": self.gemini_demo_reserve,
        }

    def is_provider_configured(self, provider_id: LiveProviderId) -> bool:
        secret = (
            self.xai_api_key
            if provider_id == "grok"
            else self.groq_api_key
            if provider_id == "groq"
            else self.gemini_api_key
        )
        if secret is None:
            return False
        raw = secret.get_secret_value().strip()
        return bool(raw) and not raw.startswith(("replace_with_", "PLACEHOLDER"))

    @property
    def provider_configured(self) -> bool:
        if self.provider_mode == "mock":
            return True
        if self.default_provider == "grok":
            return self.is_provider_configured("grok") and self.xai_paid_authorized
        if self.default_provider == "groq":
            return self.is_provider_configured("groq")
        return self.is_provider_configured("gemini")

    def config_hash(self) -> str:
        """Deterministic SHA-256 hash of non-secret operational configuration."""
        snapshot = {
            "provider_mode": self.provider_mode,
            "default_provider": self.default_provider,
            "provider_fallback_enabled": self.provider_fallback_enabled,
            "provider_fallback_provider": self.provider_fallback_provider,
            "gemini_model": self.gemini_model,
            "gemini_thinking_policy": "minimal-all-stages-v1",
            "xai_model": self.xai_model,
            "xai_base_url": self.xai_base_url,
            "xai_reasoning_effort": self.xai_reasoning_effort,
            "xai_paid_authorized": self.xai_paid_authorized,
            "xai_max_spend_usd_per_job": self.xai_max_spend_usd_per_job,
            "prompt_version": self.prompt_version,
            "gemini_rpm_cap": self.gemini_rpm_cap,
            "gemini_tpm_cap": self.gemini_tpm_cap,
            "gemini_daily_cap": self.gemini_daily_cap,
            "gemini_demo_reserve": self.gemini_demo_reserve,
            "xai_rpm_cap": self.xai_rpm_cap,
            "xai_tpm_cap": self.xai_tpm_cap,
            "xai_daily_cap": self.xai_daily_cap,
            "xai_demo_reserve": self.xai_demo_reserve,
            "groq_model": self.groq_model,
            "hosted_groq_qualification": self.hosted_groq_qualification,
            "hosted_groq_operation_limit": self.hosted_groq_operation_limit,
            "groq_base_url": self.groq_base_url,
            "groq_reasoning_effort": self.groq_reasoning_effort,
            "groq_response_format": self.groq_response_format,
            "groq_rpm_cap": self.groq_rpm_cap,
            "groq_tpm_cap": self.groq_tpm_cap,
            "groq_tpd_cap": self.groq_tpd_cap,
            "groq_daily_cap": self.groq_daily_cap,
            "groq_demo_reserve": self.groq_demo_reserve,
            "investigation_enabled": self.investigation_enabled,
            "max_context_tokens": self.max_context_tokens,
            "max_output_tokens": self.max_output_tokens,
            "synthesis_max_output_tokens": self.synthesis_max_output_tokens,
            "provider_request_timeout_sec": self.provider_request_timeout_sec,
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
