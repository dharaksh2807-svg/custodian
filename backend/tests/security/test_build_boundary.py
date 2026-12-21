"""Private evidence and owner state stay outside the runtime build context."""

from pathlib import Path


def test_private_work_and_offline_fixtures_are_excluded_from_build_context() -> None:
    root = Path(__file__).resolve().parents[3]
    patterns = set((root / ".dockerignore").read_text().splitlines())
    assert {".local", ".superpowers", "offline"} <= patterns
    dockerfile = (root / "Dockerfile").read_text()
    assert "COPY backend/custodian ./custodian" in dockerfile
    assert "COPY . " not in dockerfile
