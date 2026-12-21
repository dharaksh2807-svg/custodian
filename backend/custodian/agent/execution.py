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
from custodian.logging_utils import redact_text

if TYPE_CHECKING:
    from custodian.db.metadata import Metadata

ExecutionClass = Literal["production", "owner_development", "protected_demo"]
CredentialProfile = str
LEGACY_SCOPE = "legacy-unverified"


class OwnerDenied(ValueError):
    pass


def require_owner(meta: Metadata) -> int:
    """The UID comes from the OS and its authority from the offline migration login."""
    uid = os.geteuid()
    with meta.connect() as conn:
        enrolled = conn.execute("SELECT owner_uid FROM app.local_owner WHERE singleton").fetchone()
    if not enrolled or enrolled["owner_uid"] != uid:
        raise OwnerDenied("local_owner_required")
    return uid


@dataclass(frozen=True)
class Execution:
    classification: ExecutionClass = "production"
    credential_profile: CredentialProfile = "default"
    provider_scope: str = LEGACY_SCOPE

    def authorize(self, meta: Metadata) -> None:
        validate_profile_name(self.credential_profile)
        if self.classification != "production" or self.credential_profile != "default":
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
    ) -> Execution:
        candidate = cls(classification, credential_profile)
        candidate.authorize(meta)
        with meta.connect() as conn:
            binding = conn.execute(
                """SELECT p.project_scope FROM app.provider_credential_bindings b
                JOIN app.provider_quota_policies p USING(policy_id)
                WHERE b.credential_profile=%s ORDER BY b.recorded_at DESC,b.binding_id DESC
                LIMIT 1""",
                (credential_profile,),
            ).fetchone()
        return cls(
            classification,
            credential_profile,
            binding["project_scope"] if binding else LEGACY_SCOPE,
        )


class QuotaSnapshot(BaseModel):
    """Nonsecret owner-supplied AI Studio evidence. No live discovery is performed."""

    model_config = ConfigDict(extra="forbid")
    project_number: str = Field(pattern=r"^[0-9]{6,20}$")
    model_id: Literal["gemini-helium"]
    rpm: int = Field(ge=0, strict=True)
    tpm: int = Field(ge=0, strict=True)
    rpd: int = Field(ge=0, strict=True)
    observed_daily_used: int = Field(ge=0, strict=True)
    observed_at: AwareDatetime
    metadata_counts_toward_quota: bool = True
    free_tier_confirmed: Literal[True]
    evidence_reference: str = Field(min_length=1, max_length=300)

    @model_validator(mode="after")
    def recent(self) -> QuotaSnapshot:
        age = datetime.now(UTC) - self.observed_at
        if age < timedelta(0) or age > timedelta(hours=24):
            raise ValueError("quota snapshot must be from the preceding 24 hours")
        return self


def record_quota_snapshot(meta: Metadata, path: Path, profile: CredentialProfile) -> str:
    uid = require_owner(meta)
    validate_profile_name(profile)
    # This file contains quota evidence only. JSON fields cannot configure credentials or tools.
    if path.stat().st_size > 8192:
        raise ValueError("quota_snapshot_too_large")
    snapshot = QuotaSnapshot.model_validate_json(path.read_text())
    scope = "google-project/" + snapshot.project_number
    policy = uuid4()
    with meta.connect() as conn:
        conn.execute(
            """INSERT INTO app.provider_quota_policies
            (policy_id,project_scope,model_id,rpm,tpm,rpd,observed_daily_used,observed_at,
            metadata_counts_toward_quota,free_tier_confirmed,evidence_reference,recorded_by_uid)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,true,%s,%s)""",
            (
                policy,
                scope,
                snapshot.model_id,
                snapshot.rpm,
                snapshot.tpm,
                snapshot.rpd,
                snapshot.observed_daily_used,
                snapshot.observed_at,
                snapshot.metadata_counts_toward_quota,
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
                Jsonb({"project_scope": scope, "credential_profile": profile, "owner_uid": uid}),
            ),
        )
    return str(policy)
