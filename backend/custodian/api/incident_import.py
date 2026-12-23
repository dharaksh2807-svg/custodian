"""Scoped-capability ingestion of bounded, data-only portable snapshots."""

from __future__ import annotations

import asyncio
import hmac
import json
import re
import tempfile
import threading
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from custodian.config import Settings, get_settings
from custodian.db.metadata import Metadata
from custodian.portable import MAX_BUNDLE, MAX_FILE, Bundle
from custodian.portable_workflow import Telemetry, investigate_bundle, persist
from custodian.security import mask

router = APIRouter(prefix="/api/v1/import", tags=["incident import"])
SettingsDep = Annotated[Settings, Depends(get_settings)]
MAX_REQUEST = 7 * 1024 * 1024
SLOT = threading.Lock()
BASE = Path(__file__).resolve().parents[2]
ROOT = BASE.parent if BASE.name == "backend" else BASE


class ImportEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    schema_version: Literal["custodian-import-1"]
    manifest: Bundle
    files: dict[str, str] = Field(min_length=1, max_length=10)


def authorize(request: Request, settings: Settings) -> None:
    secret = settings.portable_import_token
    supplied = request.headers.get("X-Import-Token", "")
    if not secret or len(secret.get_secret_value()) < 32:
        raise HTTPException(
            403, "Import disabled. Configure a dedicated import capability locally."
        )
    if not hmac.compare_digest(supplied.encode(), secret.get_secret_value().encode()):
        raise HTTPException(403, "Import capability required.")
    # Browser requests must originate from this exact host. CORS is not authorization.
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Use the same-origin dashboard for incident import.")


def execute(envelope: ImportEnvelope, settings: Settings, save: bool) -> dict[str, Any]:
    if not SLOT.acquire(blocking=False):
        raise HTTPException(409, "Another import is running. Retry after it completes.")
    try:
        with Metadata(settings).runner_lock() as acquired:
            if not acquired:
                raise HTTPException(409, "Investigation runner busy. Retry after it completes.")
            with tempfile.TemporaryDirectory(prefix="custodian-import-") as directory:
                root = Path(directory)
                if set(envelope.files) != {f.path for f in envelope.manifest.files}:
                    raise ValueError("Evidence files must exactly match manifest.files paths.")
                size = 0
                for name, content in envelope.files.items():
                    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_./-]{0,239}", name):
                        raise ValueError(
                            "Use relative snapshot file names without URLs or special characters."
                        )
                    if any(
                        part in ("", ".", "..") or part.startswith(".") for part in name.split("/")
                    ):
                        raise ValueError("Traversal and hidden path components are forbidden.")
                    if name == "bundle.json":
                        raise ValueError("bundle.json is reserved for the manifest.")
                    if Path(name).suffix.lower() not in {".json", ".txt", ".log", ".md"}:
                        raise ValueError(
                            "Evidence files must use .json, .txt, .log or .md snapshot names."
                        )
                    data = content.encode("utf-8")
                    size += len(data)
                    if len(data) > MAX_FILE or size > MAX_BUNDLE or b"\x00" in data:
                        raise ValueError(
                            "Evidence exceeds size limits or contains binary data. "
                            "Use at most 64 KiB per file and 1 MiB total."
                        )
                    # Validate depth before writing any untrusted content to temporary storage.
                    try:
                        structured = json.loads(content)
                    except json.JSONDecodeError:
                        structured = content
                    mask(structured)
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding="utf-8")
                (root / "bundle.json").write_text(envelope.manifest.model_dump_json())
                result = investigate_bundle(root, "bundle.json", timeout_seconds=10)
                return persist(result, settings) if save else result
    except (ValueError, RecursionError, OSError) as error:
        # Pydantic input and snapshot contents must never appear in errors or logs.
        message = (
            "Invalid snapshot structure, digest, depth or source binding. "
            "Check schema and manifest hashes."
        )
        if isinstance(error, ValueError) and not isinstance(error, ValidationError):
            safe = str(error)
            if safe.startswith(("Evidence ", "Use relative", "Traversal ", "bundle.json ")):
                message = safe
        raise HTTPException(422, message) from None
    finally:
        SLOT.release()


@router.post("/investigate")
async def ingest(request: Request, settings: SettingsDep, save: bool = True) -> dict[str, Any]:
    authorize(request, settings)
    body = bytearray()
    try:
        async with asyncio.timeout(10):
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > MAX_REQUEST:
                    raise HTTPException(413, "Import JSON exceeds the 7 MiB transport limit.")
    except TimeoutError:
        raise HTTPException(
            408, "Import upload timed out. Retry with a complete bounded bundle."
        ) from None
    try:
        envelope = ImportEnvelope.model_validate_json(bytes(body))
    except (ValueError, RecursionError):
        raise HTTPException(
            422, "Invalid import JSON. Supply schema_version, manifest and UTF-8 files."
        ) from None
    return await asyncio.to_thread(execute, envelope, settings, save)


@router.get("/sample/{name}")
def sample(name: Literal["warehouse-quorum", "unfamiliar-cache"]) -> dict[str, Any]:
    root = ROOT / "examples/portable" / name
    manifest = json.loads((root / "bundle.json").read_text())
    return {
        "schema_version": "custodian-import-1",
        "manifest": manifest,
        "files": {f["path"]: (root / f["path"]).read_text() for f in manifest["files"]},
    }


@router.get("/schema/{name}")
def schema(name: Literal["import", "manifest", "telemetry"]) -> dict[str, Any]:
    if name == "import":
        return ImportEnvelope.model_json_schema()
    return Bundle.model_json_schema() if name == "manifest" else Telemetry.model_json_schema()
