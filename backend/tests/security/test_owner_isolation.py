"""Deterministic OS identity regression checks. No provider network traffic."""

from contextlib import contextmanager

import pytest
from custodian.agent.execution import OwnerDenied, require_owner


def test_runtime_uid_is_denied_even_if_legacy_owner_enrollment_matches(monkeypatch):
    class Meta:
        @contextmanager
        def connect(self):
            yield self

        def execute(self, query):
            return self

        def fetchone(self):
            return {"owner_uid": 65532}

    monkeypatch.setattr("custodian.agent.execution.os.geteuid", lambda: 65532)
    with pytest.raises(OwnerDenied, match="local_owner_required"):
        require_owner(Meta())


def test_setup_preserves_owner_uid_and_rejects_reserved_runtime_uid(monkeypatch, tmp_path):
    import os
    import runpy
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    setup = runpy.run_path(str(root / "scripts/setup_local.py"))["environment"]
    monkeypatch.setattr(os, "getuid", lambda: 1000)
    env_file = tmp_path / ".env"
    assert setup(env_file, 8010)
    assert "CUSTODIAN_OWNER_UID=1000\n" in env_file.read_text()
    assert env_file.stat().st_mode & 0o777 == 0o600
    assert not setup(env_file, 8010)
    monkeypatch.setattr(os, "getuid", lambda: 65532)
    with pytest.raises(ValueError, match="reserved"):
        setup(tmp_path / "reserved.env", 8010)


def test_offline_enrollment_rejects_runtime_uid_before_writing(monkeypatch):
    from logiflow.migrate import enroll_owner

    monkeypatch.setenv("CUSTODIAN_OWNER_UID", "65532")
    with pytest.raises(ValueError, match="distinct from runtime UID"):
        enroll_owner(None)
