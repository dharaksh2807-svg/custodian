"""Standalone live smoke is disabled. Use the accounted owner CLI workflow."""

import json


def main() -> int:
    print(json.dumps({
        "status": "BLOCKED",
        "reason": "standalone_smoke_disabled",
        "workflow": "python -m custodian.cli verify-model, then run with explicit owner authorization",
        "requests_sent": 0,
    }))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
