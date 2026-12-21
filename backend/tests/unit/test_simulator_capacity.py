"""Owner-approved capacity bounds and fail-closed storage admission."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from logiflow.simulator import Simulator, SimulatorSettings, StorageBackpressure
from pydantic import ValidationError


def test_capacity_defaults_and_retention_remain_bounded() -> None:
    settings = SimulatorSettings(logiflow_writer_dsn="unused")
    assert settings.source_max_rows == 2_000_000
    assert settings.source_max_storage_bytes == 4_000_000_000
    assert settings.source_retention_hours == 168
    for hours in (0, 169):
        with pytest.raises(ValidationError):
            SimulatorSettings(logiflow_writer_dsn="unused", source_retention_hours=hours)
    for field, value in (
        ("source_max_rows", 2_000_001),
        ("source_max_rows", 0),
        ("source_max_storage_bytes", 4_000_000_001),
        ("source_max_storage_bytes", 64 * 1024 * 1024),
    ):
        with pytest.raises(ValidationError):
            SimulatorSettings(logiflow_writer_dsn="unused", **{field: value})


@pytest.mark.parametrize(
    "remaining,allowed", [(64 * 1024 * 1024 + 1, True), (64 * 1024 * 1024, False), (0, False)]
)
def test_storage_guard_reserves_headroom(remaining: int, allowed: bool) -> None:
    sim = object.__new__(Simulator)
    sim.settings = SimulatorSettings(logiflow_writer_dsn="unused")
    sim.conn = MagicMock()
    sim.conn.execute.return_value.fetchone.return_value = {
        "storage_bytes": 4_000_000_000 - remaining
    }
    assert sim.storage_available() is allowed


def test_storage_probe_failure_cannot_admit_writes() -> None:
    sim = object.__new__(Simulator)
    sim.settings = SimulatorSettings(logiflow_writer_dsn="unused")
    sim.conn = MagicMock()
    sim.conn.execute.side_effect = RuntimeError("storage unavailable")
    with pytest.raises(RuntimeError, match="storage unavailable"):
        sim.storage_available()


@pytest.mark.parametrize("operation", ["seed", "process"])
def test_writer_stages_cannot_bypass_storage_admission(operation: str) -> None:
    sim = object.__new__(Simulator)
    sim.conn = MagicMock()
    sim.storage_available = MagicMock(return_value=False)
    with pytest.raises(StorageBackpressure):
        if operation == "seed":
            sim.seed()
        else:
            sim._process(datetime(2026, 12, 20, tzinfo=UTC))
    sim.conn.execute.assert_not_called()


@pytest.mark.parametrize("percent,level", [(79, None), (80, "warning"), (90, "critical")])
def test_storage_warning_thresholds(
    percent: int, level: str | None, capsys: pytest.CaptureFixture[str]
) -> None:
    sim = object.__new__(Simulator)
    sim.settings = SimulatorSettings(logiflow_writer_dsn="unused")
    sim.conn = MagicMock()
    sim.conn.execute.return_value.fetchone.return_value = {
        "storage_bytes": 4_000_000_000 * percent // 100
    }
    assert sim.storage_available()
    output = capsys.readouterr().out
    assert (level in output) if level else not output
