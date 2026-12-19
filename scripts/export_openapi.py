"""Export versioned OpenAPI and frozen v1 contract schemas for drift detection."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from custodian.api.schemas import (
    DiagnosisReport,
    EvidenceSummary,
    IncidentSummary,
    InvestigationSummary,
    PlatformStatusResponse,
    RetryInvestigationRequest,
    RetryInvestigationResponse,
    SignalSummary,
    TraceEvent,
)
from custodian.config import Settings
from custodian.main import create_app


def build_contract_bundle() -> dict[str, object]:
    app = create_app(Settings(app_env="test", provider_mode="mock"))
    openapi = app.openapi()
    frozen_models = {
        "PlatformStatusResponse": PlatformStatusResponse.model_json_schema(),
        "SignalSummary": SignalSummary.model_json_schema(),
        "IncidentSummary": IncidentSummary.model_json_schema(),
        "InvestigationSummary": InvestigationSummary.model_json_schema(),
        "EvidenceSummary": EvidenceSummary.model_json_schema(),
        "DiagnosisReport": DiagnosisReport.model_json_schema(),
        "TraceEvent": TraceEvent.model_json_schema(),
        "RetryInvestigationRequest": RetryInvestigationRequest.model_json_schema(),
        "RetryInvestigationResponse": RetryInvestigationResponse.model_json_schema(),
    }
    return {
        "contract_version": "1",
        "openapi": openapi,
        "frozen_v1_schemas": frozen_models,
    }


def main() -> int:
    output_path = ROOT / "docs" / "openapi_v1.json"
    bundle = build_contract_bundle()
    rendered = json.dumps(bundle, indent=2, sort_keys=True) + "\n"
    if "--check" in sys.argv:
        if not output_path.exists():
            print(f"MISSING contract snapshot: {output_path}", file=sys.stderr)
            return 1
        existing = output_path.read_text(encoding="utf-8")
        if existing != rendered:
            print("Contract drift detected in docs/openapi_v1.json", file=sys.stderr)
            return 1
        print("Contract snapshot matches current schemas.")
        return 0
    output_path.write_text(rendered, encoding="utf-8")
    print(f"Wrote {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
