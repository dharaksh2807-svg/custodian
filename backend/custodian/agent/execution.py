"""Local OS-owner authorization and immutable provider execution classifications."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal
from uuid import uuid4

from psycopg.types.json import Jsonb
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from custodian.agent.credentials import validate_profile_name
from custodian.agent.providers import LiveProviderId
from custodian.logging_utils import redact_text

if TYPE_CHECKING:
    from custodian.db.metadata import Metadata

ExecutionClass = Literal["production", "owner_development", "protected_demo"]
CredentialProfile = str
RUNTIME_UID = 65532
LEGACY_SCOPE = "legacy-unverified"
XAI_UNVERIFIED_SCOPE = "xai-unverified"
GROQ_UNVERIFIED_SCOPE = "groq-unverified"


class OwnerDenied(ValueError):
    pass


def require_owner(meta: Metadata) -> int:
    """The UID comes from the OS and its authority from the offline migration login."""
    uid = os.geteuid()
    if uid == RUNTIME_UID:
        raise OwnerDenied("local_owner_required")
    with meta.connect() as conn:
        enrolled = conn.execute("SELECT owner_uid FROM app.local_owner WHERE singleton").fetchone()
    if not enrolled or enrolled["owner_uid"] != uid:
        raise OwnerDenied("local_owner_required")
    return uid


def default_scope_for_provider(provider_id: LiveProviderId) -> str:
    if provider_id == "grok":
        return XAI_UNVERIFIED_SCOPE
    if provider_id == "groq":
        return GROQ_UNVERIFIED_SCOPE
    return LEGACY_SCOPE


@dataclass(frozen=True)
class Execution:
    classification: ExecutionClass = "production"
    credential_profile: CredentialProfile = "default"
    provider_scope: str = LEGACY_SCOPE
    provider_id: LiveProviderId = "gemini"
    fallback_enabled: bool = False
    fallback_provider: LiveProviderId | None = None

    def authorize(self, meta: Metadata) -> None:
        validate_profile_name(self.credential_profile)
        if self.fallback_enabled and self.fallback_provider is None:
            raise ValueError("fallback_provider_required")
        if self.fallback_enabled and self.fallback_provider == self.provider_id:
            raise ValueError("fallback_provider_matches_primary")
        hosted_groq = (
            meta.settings.hosted_groq_qualification
            and meta.settings.app_env == "demo"
            and self.classification == "production"
            and self.credential_profile == "default"
            and (
                (self.provider_id == "groq" and not self.fallback_enabled)
                or (
                    self.provider_id == "gemini"
                    and self.fallback_enabled
                    and self.fallback_provider == "groq"
                )
            )
        )
        if not hosted_groq and (
            self.classification != "production"
            or self.credential_profile != "default"
            or self.provider_id != "gemini"
            or self.fallback_enabled
        ):
            require_owner(meta)

    def matches(self, job: dict[str, Any]) -> bool:
        return bool(
            self.classification == job["execution_class"]
            and self.credential_profile == job["credential_profile"]
            and self.provider_scope == job["provider_scope"]
        )

    @classmethod
    def resolve(
        cls,
        meta: Metadata,
        classification: ExecutionClass = "production",
        credential_profile: CredentialProfile = "default",
        *,
        provider_id: LiveProviderId = "gemini",
        fallback_enabled: bool = False,
        fallback_provider: LiveProviderId | None = None,
    ) -> Execution:
        candidate = cls(
            classification=classification,
            credential_profile=credential_profile,
            provider_scope=default_scope_for_provider(provider_id),
            provider_id=provider_id,
            fallback_enabled=fallback_enabled,
            fallback_provider=fallback_provider if fallback_enabled else None,
        )
        candidate.authorize(meta)
        with meta.connect() as conn:
            binding = conn.execute(
                """SELECT p.project_scope FROM app.provider_credential_bindings b
                JOIN app.provider_quota_policies p USING(policy_id)
                WHERE b.credential_profile=%s AND p.provider_id=%s
                ORDER BY b.recorded_at DESC,b.binding_id DESC
                LIMIT 1""",
                (credential_profile, provider_id),
            ).fetchone()
        return cls(
            classification=classification,
            credential_profile=credential_profile,
            provider_scope=binding["project_scope"]
            if binding
            else default_scope_for_provider(provider_id),
            provider_id=provider_id,
            fallback_enabled=fallback_enabled,
            fallback_provider=fallback_provider if fallback_enabled else None,
        )


class QuotaSnapshot(BaseModel):
    """Nonsecret owner-supplied provider quota evidence. No live discovery is performed."""

    model_config = ConfigDict(extra="forbid")
    provider_id: LiveProviderId = "gemini"
    project_number: str | None = Field(default=None, pattern=r"^[0-9]{6,20}$")
    account_id: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]{4,48}$")
    org_id: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]{4,64}$")
    model_id: str = Field(min_length=1, max_length=80)
    rpm: int = Field(ge=0, strict=True)
    tpm: int = Field(ge=0, strict=True)
    rpd: int = Field(ge=0, strict=True)
    tpd: int | None = Field(default=None, ge=0, strict=True)
    observed_daily_used: int = Field(ge=0, strict=True)
    observed_at: AwareDatetime
    metadata_counts_toward_quota: bool = True
    free_tier_confirmed: bool = False
    paid_credits_confirmed: bool = False
    evidence_reference: str = Field(min_length=1, max_length=300)

    @model_validator(mode="after")
    def validate_provider_attestation(self) -> QuotaSnapshot:
        age = datetime.now(UTC) - self.observed_at
        if age < timedelta(0) or age > timedelta(hours=24):
            raise ValueError("quota snapshot must be from the preceding 24 hours")
        if self.provider_id == "gemini":
            if self.model_id != "gemini-helium":
                raise ValueError("gemini quota snapshot must specify gemini-helium")
            if not self.project_number:
                raise ValueError("gemini quota snapshot requires project_number")
            if not self.free_tier_confirmed:
                raise ValueError("gemini quota snapshot requires free_tier_confirmed=true")
        elif self.provider_id == "groq":
            if not self.org_id:
                raise ValueError("groq quota snapshot requires org_id")
            if not self.free_tier_confirmed:
                raise ValueError("groq quota snapshot requires free_tier_confirmed=true")
            if any(ch.isspace() for ch in self.model_id):
                raise ValueError("groq model_id cannot contain whitespace")
        else:
            if not self.account_id:
                raise ValueError("grok quota snapshot requires account_id")
            if not self.paid_credits_confirmed:
                raise ValueError("grok quota snapshot requires paid_credits_confirmed=true")
            if any(ch.isspace() for ch in self.model_id):
                raise ValueError("grok model_id cannot contain whitespace")
        return self


def record_quota_snapshot(meta: Metadata, path: Path, profile: CredentialProfile) -> str:
    uid = require_owner(meta)
    validate_profile_name(profile)
    # This file contains quota evidence only. JSON fields cannot configure credentials or tools.
    if path.stat().st_size > 8192:
        raise ValueError("quota_snapshot_too_large")
    snapshot = QuotaSnapshot.model_validate_json(path.read_text())
    if snapshot.provider_id == "gemini":
        assert snapshot.project_number is not None
        scope = "google-project/" + snapshot.project_number
        tier_flag = snapshot.free_tier_confirmed
    elif snapshot.provider_id == "groq":
        assert snapshot.org_id is not None
        scope = "groq-org/" + snapshot.org_id
        tier_flag = snapshot.free_tier_confirmed
    else:
        assert snapshot.account_id is not None
        scope = "xai-account/" + snapshot.account_id
        tier_flag = snapshot.paid_credits_confirmed
    policy = uuid4()
    with meta.connect() as conn:
        conn.execute(
            """INSERT INTO app.provider_quota_policies
            (policy_id,provider_id,project_scope,model_id,rpm,tpm,rpd,observed_daily_used,
            observed_at,metadata_counts_toward_quota,free_tier_confirmed,evidence_reference,
            recorded_by_uid)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                policy,
                snapshot.provider_id,
                scope,
                snapshot.model_id,
                snapshot.rpm,
                snapshot.tpm,
                snapshot.rpd,
                snapshot.observed_daily_used,
                snapshot.observed_at,
                snapshot.metadata_counts_toward_quota,
                tier_flag,
                redact_text(snapshot.evidence_reference),
                uid,
            ),
        )
        conn.execute(
            """INSERT INTO app.provider_credential_bindings
            (binding_id,credential_profile,policy_id,recorded_by_uid) VALUES(%s,%s,%s,%s)""",
            (uuid4(), profile, policy, uid),
        )
        conn.execute(
            """INSERT INTO app.audit_events
            (occurred_at,action,actor_type,target,outcome,details)
            VALUES(clock_timestamp(),'provider_quota_attestation','operator',%s,'recorded',%s)""",
            (
                str(policy),
                Jsonb(
                    {
                        "provider_id": snapshot.provider_id,
                        "project_scope": scope,
                        "credential_profile": profile,
                        "owner_uid": uid,
                    }
                ),
            ),
        )
    return str(policy)
