"""Explicit Gemini and Grok credential profiles with owner-isolated authorization."""

from __future__ import annotations

import hashlib
import re
from typing import TYPE_CHECKING, Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

if TYPE_CHECKING:
    from custodian.config import Settings

PROFILE_PATTERN = r"^[a-z][a-z0-9_]{0,47}$"
ProfileName = Annotated[str, Field(pattern=PROFILE_PATTERN)]
CredentialProviderId = Literal["gemini", "grok", "groq"]


def validate_profile_name(name: str) -> str:
    if not re.fullmatch(PROFILE_PATTERN, name):
        raise ValueError("invalid_credential_profile")
    return name


class GeminiCredential(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    name: ProfileName
    api_key: SecretStr | None = None
    authorized: bool = Field(default=False, strict=True)
    enabled: bool = Field(default=True, strict=True)
    provider: Literal["gemini"] = "gemini"
    model: Literal["gemini-helium"] = "gemini-helium"

    @property
    def configured(self) -> bool:
        value = self.api_key.get_secret_value().strip() if self.api_key else ""
        return bool(value) and not value.startswith(("replace_with_", "PLACEHOLDER"))


class GrokCredential(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    name: ProfileName
    api_key: SecretStr | None = None
    authorized: bool = Field(default=False, strict=True)
    enabled: bool = Field(default=True, strict=True)
    provider: Literal["grok"] = "grok"
    model: str = "grok-4.3"

    @field_validator("model")
    @classmethod
    def validate_model(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or any(ch.isspace() for ch in cleaned):
            raise ValueError("grok model must be a non-empty identifier without whitespace")
        return cleaned

    @property
    def configured(self) -> bool:
        value = self.api_key.get_secret_value().strip() if self.api_key else ""
        return bool(value) and not value.startswith(("replace_with_", "PLACEHOLDER"))


class GroqCredential(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    name: ProfileName
    api_key: SecretStr | None = None
    authorized: bool = Field(default=False, strict=True)
    enabled: bool = Field(default=True, strict=True)
    provider: Literal["groq"] = "groq"
    model: str = "openai/gpt-oss-120b"
    org_id: str | None = Field(default=None, max_length=64)

    @field_validator("model")
    @classmethod
    def validate_model(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or any(ch.isspace() for ch in cleaned):
            raise ValueError("groq model must be a non-empty identifier without whitespace")
        return cleaned

    @property
    def configured(self) -> bool:
        value = self.api_key.get_secret_value().strip() if self.api_key else ""
        return bool(value) and not value.startswith(("replace_with_", "PLACEHOLDER"))


ProviderCredential = GeminiCredential | GrokCredential | GroqCredential


def credential_registry(
    settings: Settings, provider_id: CredentialProviderId = "gemini"
) -> dict[str, ProviderCredential]:
    if provider_id == "groq":
        groq_registry: dict[str, ProviderCredential] = {
            "default": GroqCredential(
                name="default",
                api_key=settings.groq_api_key,
                authorized=True,
                model=settings.groq_model,
                org_id=settings.groq_org_id,
            ),
        }
        for groq_profile in settings.groq_credential_profiles:
            groq_registry[groq_profile.name] = groq_profile
        return groq_registry
    if provider_id == "grok":
        grok_registry: dict[str, ProviderCredential] = {
            "default": GrokCredential(
                name="default",
                api_key=settings.xai_api_key,
                authorized=True,
                model=settings.xai_model,
            ),
        }
        for grok_profile in settings.xai_credential_profiles:
            grok_registry[grok_profile.name] = grok_profile
        return grok_registry
    registry: dict[str, ProviderCredential] = {
        "default": GeminiCredential(
            name="default",
            api_key=settings.gemini_api_key,
            authorized=True,
            model=settings.gemini_model,
        ),
        "alternative": GeminiCredential(
            name="alternative",
            api_key=settings.gemini_alternative_api_key,
            authorized=True,
            model=settings.gemini_model,
        ),
    }
    for name in ("teammate_1", "teammate_2", "alternative_1", "alternative_2"):
        registry[name] = GeminiCredential(name=name)
    for gemini_profile in settings.gemini_credential_profiles:
        registry[gemini_profile.name] = gemini_profile
    return registry


def selected_credential(
    settings: Settings, name: str, provider_id: CredentialProviderId = "gemini"
) -> ProviderCredential:
    validate_profile_name(name)
    profile = credential_registry(settings, provider_id).get(name)
    if profile is None or not profile.configured:
        raise ValueError("credential_unavailable")
    if not profile.enabled:
        raise ValueError("credential_disabled")
    if not profile.authorized:
        raise ValueError("credential_not_authorized")
    return profile


def credential_revision(
    settings: Settings, name: str, provider_id: CredentialProviderId = "gemini"
) -> str | None:
    """Private equality marker for queued credentials, excluded from exports."""
    profile = credential_registry(settings, provider_id).get(name)
    if profile is None or not profile.configured or profile.api_key is None:
        return None
    return hashlib.sha256(profile.api_key.get_secret_value().encode()).hexdigest()


def profile_status(
    settings: Settings, provider_id: CredentialProviderId = "gemini"
) -> list[dict[str, Any]]:
    from custodian.agent.budget import Budget
    from custodian.agent.execution import Execution, require_owner
    from custodian.db.metadata import Metadata

    meta = Metadata(settings)
    require_owner(meta)
    output = []
    for name, profile in credential_registry(settings, provider_id).items():
        execution = Execution.resolve(meta, "owner_development", name, provider_id=provider_id)
        quota = Budget(settings, execution).summary()
        expected_available = (
            f"xai/{profile.model}"
            if provider_id == "grok"
            else f"groq/{profile.model}"
            if provider_id == "groq"
            else f"models/{profile.model}"
        )
        with meta.connect() as conn:
            model_verified = bool(
                conn.execute(
                    """SELECT 1 FROM app.model_verifications v
                JOIN app.provider_requests q USING(request_id)
                WHERE v.model_id=%s AND v.available_name=%s
                AND q.credential_profile=%s
                AND (q.provider_id=%s OR (q.provider_id IS NULL AND %s='gemini'))
                AND q.provider_scope IN (%s,'legacy-unverified','xai-unverified','groq-unverified')
                AND v.verified_at>clock_timestamp()-interval '24 hours' LIMIT 1""",
                    (
                        profile.model,
                        expected_available,
                        name,
                        provider_id,
                        provider_id,
                        execution.provider_scope,
                    ),
                ).fetchone()
            )
        state = (
            "unavailable"
            if not profile.configured
            else "disabled"
            if not profile.enabled
            else "unauthorized"
            if not profile.authorized
            else "paid_not_authorized"
            if provider_id == "grok" and not settings.xai_paid_authorized
            else "unverified"
            if not quota["quota_verified"]
            else "stale_snapshot"
            if not (
                quota["capacity_snapshot_current"]
                or quota.get("machine_verification_current", False)
            )
            else "quota_exhausted"
            if quota["available"] < 2
            else "rate_limited"
            if quota["rpm"] >= quota["rpm_cap"]
            else "token_limited"
            if quota["tpm"]
            + (
                min(settings.synthesis_max_output_tokens, 3072) + 1024
                if provider_id == "groq"
                else settings.max_context_tokens
            )
            > quota["tpm_cap"]
            else "model_verification_required"
            if not model_verified
            else "eligible"
        )
        output.append(
            {
                "name": name,
                "provider": profile.provider,
                "model": profile.model,
                "configured": profile.configured,
                "enabled": profile.enabled,
                "authorized": profile.authorized,
                "paid_authorized": (
                    settings.xai_paid_authorized if provider_id == "grok" else True
                ),
                "model_verified": model_verified,
                "status": state,
                "project_binding": execution.provider_scope,
                "quota": quota,
            }
        )
    return output
