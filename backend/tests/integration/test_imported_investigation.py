"""Scripted provider fixtures over isolated PostgreSQL. No live provider dispatch."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import psycopg
import pytest
from custodian.agent.provider import FunctionRequest, ProviderTurn
from custodian.config import Settings
from custodian.db.imported import ImportedStore
from custodian.db.metadata import InvestigationError, Metadata
from custodian.monitor.coordinator import run_once
from custodian.portable import inspect_bundle
from psycopg.types.json import Jsonb
from pydantic import SecretStr
from test_phase04 import Scripted
from test_phase04 import prepared as prepared
from test_platform import migrated as migrated
from test_platform import sim as sim
from test_quota_separation import quota_case as quota_case

pytestmark = pytest.mark.integration


class ImportedScript(Scripted):
    async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
        self.turns += 1
        if not kwargs["final"]:
            if self.turns == 1:
                initial = json.loads(contents[0]["user"])
                assert "root_cause" not in initial and "cause" not in initial
            operation = "list_snapshots" if self.turns == 1 else "get_records"
            offset = next(
                (
                    r["next_offset"]
                    for c in reversed(contents)
                    for r in c.get("responses", [])
                    if r.get("next_offset") is not None
                ),
                0,
            )
            return ProviderTurn(
                content={"model": "SCRIPTED"},
                calls=[
                    FunctionRequest(
                        operation,
                        ({"offset": offset} if operation == "get_records" else {})
                        | {
                            "hypothesis": "SCRIPTED public hypothesis",
                            "hypothesis_state": "testing",
                        },
                        str(self.turns),
                    )
                ],
                usage={"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
            )
        packet = json.loads(contents[0]["user"])
        records = [r for c in packet["retrieved_evidence"] for r in c["records"] if "ref" in r]
        cause = next(r for r in records if r["kind"] == "check" and r["data"]["failed"] > 0)
        rival = next(
            r
            for r in records
            if r["kind"] == "check"
            and r["data"]["execution_id"] == cause["data"]["execution_id"]
            and r["data"]["kind"] != cause["data"]["kind"]
            and r["data"]["failed"] == 0
        )
        proposal = dict(
            outcome="candidate",
            summary="SCRIPTED provider fixture",
            cause=cause["ref"],
            root_component=cause["data"]["component"],
            mechanism=cause["data"]["kind"],
            alternatives=[rival["ref"]],
            comparisons=[
                dict(
                    check=c["ref"],
                    predicate="equal",
                    **{
                        role: next(
                            r["ref"]
                            for r in records
                            if r["kind"] == "fact"
                            and r["data"]["check_id"] == c["data"]["id"]
                            and r["data"]["role"] == role
                        )
                        for role in ("required", "actual")
                    },
                )
                for c in (cause, rival)
            ],
            claims=[
                dict(record=cause["ref"], field="observed", relation="supports"),
                dict(record=rival["ref"], field="observed", relation="contradicts"),
            ],
            missing_evidence=[],
            limitations=["Offline scripted provider"],
        )
        comparisons = proposal.pop("comparisons")
        proposal.pop("claims")
        proposal["model_contract"] = "snapshot-selections-1"
        proposal["cause"] = comparisons[0]
        proposal["alternatives"] = [
            {
                "comparison": comparison,
                "assessment": "SCRIPTED selected passing control in the same execution",
            }
            for comparison in comparisons[1:]
        ]
        proposal["observations"] = []
        proposal["healthy_comparisons"] = []
        return ProviderTurn(
            content={"model": "SCRIPTED"},
            text=json.dumps(proposal),
            usage={"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
        )


async def test_imported_normal_entry_point_shares_accounting_and_preserves_origin(
    prepared: Any,
    tmp_path: Path,
) -> None:
    settings, _ = prepared
    meta = Metadata(settings)
    session = uuid4()
    now = datetime.now(UTC)
    with meta.connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,created_at,expires_at) VALUES(%s,%s,%s,%s,%s)",
            (session, "a" * 64, "b" * 64, now, now + timedelta(hours=1)),
        )
    root = Path(__file__).resolve().parents[2]
    if root.name == "backend":
        root = root.parent
    bundle = inspect_bundle(root / "examples/portable/sample-01", "bundle.json")
    store = ImportedStore(settings)
    job = store.enqueue(session, bundle, uuid4(), kind="custom")
    provider = ImportedScript()
    assert await run_once(settings, job, provider)
    assert provider.tool_declarations is None and provider.response_schema is None
    with meta.connect() as conn:
        row = conn.execute(
            "SELECT * FROM app.imported_results WHERE investigation_id=%s", (job,)
        ).fetchone()
        status = conn.execute(
            "SELECT * FROM app.investigations WHERE investigation_id=%s", (job,)
        ).fetchone()
        requests = conn.execute(
            "SELECT count(*) AS n FROM app.provider_requests WHERE investigation_id=%s", (job,)
        ).fetchone()["n"]
        native = conn.execute(
            "SELECT count(*) AS n FROM app.evidence WHERE investigation_id=%s", (job,)
        ).fetchone()["n"]
    assert status["state"] == "diagnosed" and row["result"]["confidence"]["score"] == 100
    assert status["incident_id"] is None and native == 0
    assert (
        requests == status["request_count"] == provider.turns
        and status["tool_count"] == provider.turns - 1
    )
    assert row["result"]["execution_mode"] == "mock"
    assert row["result"]["root_cause"]["component"] == "warehouse/loader"
    from custodian.qualification import export_result

    receipt = export_result(meta, job, tmp_path)
    assert receipt["result_sha256"] == row["result_sha256"]
    assert json.loads((tmp_path / "report.json").read_text()) == row["result"]
    assert "Host confidence 100/100" in (tmp_path / "report.txt").read_text()
    assert all((tmp_path / name).stat().st_mode & 0o777 == 0o600 for name in receipt["files"])
    with pytest.raises(FileExistsError):
        export_result(meta, job, tmp_path)
    with pytest.raises(InvestigationError, match="scoped_export"):
        meta.export(job)
    with meta.connect() as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute(
            "UPDATE app.imported_results SET result=%s WHERE investigation_id=%s", (Jsonb({}), job)
        )


async def test_imported_repair_receives_rejected_proposal_and_selected_captured_records(
    prepared: Any,
) -> None:
    class Repairing(ImportedScript):
        final_calls = 0

        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if not kwargs["final"]:
                return turn
            self.final_calls += 1
            if self.final_calls == 1:
                proposal = json.loads(turn.text)
                proposal["cause"]["predicate"] = "at_least"
                proposal["root_component"] = "analytics/orders"
                turn.text = json.dumps(proposal)
            else:
                packet = json.loads(contents[0]["user"])
                repair = packet["repair_context"]
                assert repair["previous_proposal"]["cause"]["predicate"] == "at_least"
                assert repair["previous_proposal"]["root_component"] == "analytics/orders"
                cause = repair["previous_proposal"]["cause"]
                assert (
                    repair["selected_records"][cause["actual"]]["data"]["component"]
                    == "warehouse/loader"
                )
                assert packet["repair_errors"][0]["code"] == "mechanism_check_mismatch"
            return turn

    settings, _ = prepared
    job = new_imported_job(settings)
    provider = Repairing()
    await run_once(settings, job, provider)
    assert provider.final_calls == 2
    assert Metadata(settings).status(job)["state"] == "diagnosed"


async def test_judge_session_authorization_isolation_reports_and_public_bounds(
    prepared: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from custodian.api import judge
    from custodian.main import create_app
    from fastapi.testclient import TestClient

    settings, _ = prepared
    token = "synthetic-import-session-capability-" + str(uuid4())
    settings = settings.model_copy(update={"portable_import_token": SecretStr(token)})
    app = create_app(settings)
    with TestClient(app) as first, TestClient(app) as other:
        workspace = first.get("/api/v1/judge/workspace")
        assert workspace.status_code == 200
        assert "HttpOnly" in workspace.headers["set-cookie"]
        assert "SameSite=strict" in workspace.headers["set-cookie"]
        assert other.get("/api/v1/judge/workspace").status_code == 200
        assert (
            first.get(
                "/api/v1/judge/workspace", headers={"Origin": "https://foreign.invalid"}
            ).status_code
            == 403
        )
        path = "/api/v1/judge/samples/sample-01"
        key = str(uuid4())
        # Real API never represents a mock response as public live execution.
        assert first.post(path, json={"idempotency_key": key}).status_code == 503
        assert first.post("/api/v1/judge/import", content="{").status_code == 403
        # Only this offline fixture bypasses live admission. Worker remains explicitly mock.
        monkeypatch.setattr(judge, "live_admission", lambda _: None)
        assert (
            first.post(path, json={"idempotency_key": key, "provider": "groq"}).status_code == 422
        )
        admitted = first.post(path, json={"idempotency_key": key})
        assert admitted.status_code == 202, admitted.text
        job = admitted.json()["investigation_id"]
        assert first.post(path, json={"idempotency_key": key}).json()["investigation_id"] == job
        assert other.get(f"/api/v1/judge/investigations/{job}").status_code == 404
        assert other.post(f"/api/v1/judge/investigations/{job}/cancel").status_code == 404
        assert other.get("/api/v1/judge/investigations").json()["items"] == []
        assert await run_once(settings, UUID(job), ImportedScript())
        result = first.get(f"/api/v1/judge/investigations/{job}")
        assert result.status_code == 200, result.text
        assert result.headers["cache-control"] == "private, no-store"
        assert result.json()["report"]["outcome"] == "diagnosed"
        assert result.json()["report"]["execution_mode"] == "mock"
        assert len(result.json()["provider"]) >= 3
        assert result.json()["model_outputs"][0]["details"]["original_sha256"]
        assert first.get(f"/api/v1/judge/investigations/{job}/report.txt").status_code == 200
        assert (
            first.get(f"/api/v1/judge/investigations/{job}/trace").json()["tools"]
            == result.json()["tools"]
        )
        assert first.get(f"/api/v1/investigations/{job}/export").status_code != 200
        second = first.post(path, json={"idempotency_key": str(uuid4())})
        assert second.status_code == 202
        assert first.post(path, json={"idempotency_key": str(uuid4())}).status_code == 429
        assert (
            first.post(
                f"/api/v1/judge/investigations/{second.json()['investigation_id']}/cancel"
            ).status_code
            == 200
        )
        historical = create_app(settings.model_copy(update={"app_env": "demo"}))
        with TestClient(historical) as public:
            assert public.get("/api/v1/portable").status_code == 403


def new_imported_job(settings):
    import hashlib

    session = uuid4()
    now = datetime.now(UTC)
    with Metadata(settings).connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,created_at,expires_at) "
            "VALUES(%s,%s,%s,%s,%s)",
            (
                session,
                hashlib.sha256(session.bytes).hexdigest(),
                "d" * 64,
                now,
                now + timedelta(hours=1),
            ),
        )
    root = Path(__file__).resolve().parents[2]
    root = root.parent if root.name == "backend" else root
    return ImportedStore(settings).enqueue(
        session,
        inspect_bundle(root / "examples/portable/sample-01", "bundle.json"),
        uuid4(),
        kind="custom",
    )


async def test_imported_provider_rejection_retains_redacted_diagnostic(prepared: Any) -> None:
    from custodian.agent.provider import ProviderError

    class Rejected(ImportedScript):
        async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
            raise ProviderError(
                "provider_bad_request",
                "Unexpected tool argument for get_records; api_key=private-fixture-value",
                status_code=400,
                provider_id="groq",
            )

    settings, _ = prepared
    job = new_imported_job(settings)
    await run_once(settings, job, Rejected())
    with Metadata(settings).connect() as conn:
        row = conn.execute(
            "SELECT r.safe_response FROM app.provider_results r "
            "JOIN app.provider_requests q USING(request_id) WHERE q.investigation_id=%s",
            (job,),
        ).fetchone()
    detail = row["safe_response"]
    assert detail["status_code"] == 400 and detail["stage"] == "gathering"
    assert "Unexpected tool argument" in detail["message"]
    assert "private-fixture-value" not in json.dumps(detail)


@pytest.mark.parametrize("stage", ["gathering", "synthesis", "repair", "quota"])
async def test_imported_cancellation_closes_accounting_and_preserves_scoped_result(
    prepared: Any,
    monkeypatch: pytest.MonkeyPatch,
    stage: str,
) -> None:
    import asyncio

    from custodian.agent.budget import Budget, BudgetStop

    entered = asyncio.Event()

    class Waiting(ImportedScript):
        final_seen = False

        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            if stage == "gathering" or (
                kwargs["final"] and (stage == "synthesis" or self.final_seen)
            ):
                entered.set()
                await asyncio.sleep(60)
            turn = await super().generate(contents, system, **kwargs)
            if stage == "repair" and kwargs["final"]:
                self.final_seen = True
                turn.text = "{invalid"
            return turn

    if stage == "quota":

        def congested(*args: Any, **kwargs: Any) -> UUID:
            entered.set()
            raise BudgetStop("rpm_budget", retry_after_sec=1)

        monkeypatch.setattr(Budget, "reserve", congested)
    settings, _ = prepared
    meta = Metadata(settings)
    job = new_imported_job(settings)
    task = asyncio.create_task(run_once(settings, job, Waiting()))
    await asyncio.wait_for(entered.wait(), 3)
    meta.cancel(job)
    await asyncio.wait_for(task, 3)
    assert meta.status(job)["termination_code"] == "cancelled"
    with meta.connect() as conn:
        rows = conn.execute(
            "SELECT q.request_id,r.status FROM app.provider_requests q "
            "LEFT JOIN app.provider_results r USING(request_id) "
            "WHERE q.investigation_id=%s ORDER BY q.requested_at",
            (job,),
        ).fetchall()
        report = conn.execute(
            "SELECT result FROM app.imported_results WHERE investigation_id=%s", (job,)
        ).fetchone()["result"]
    assert all(r["status"] is not None for r in rows)
    assert not rows if stage == "quota" else rows[-1]["status"] == "interrupted"
    assert report["root_cause"] is None and report["confidence"]["score"] == 0


async def test_imported_restart_abstains_without_changing_immutable_input(prepared: Any) -> None:
    from custodian.evidence.ledger import digest

    settings, _ = prepared
    meta = Metadata(settings)
    job = new_imported_job(settings)
    store = ImportedStore(settings)
    source = digest(store.source(job))
    assert meta.claim(job)
    meta.recover()
    assert meta.status(job)["state"] == "interrupted"
    assert meta.status(job)["termination_code"] == "service_restart"
    assert digest(store.source(job)) == source
    with meta.connect() as conn:
        result = conn.execute(
            "SELECT result FROM app.imported_results WHERE investigation_id=%s", (job,)
        ).fetchone()["result"]
    assert result["root_cause"] is None and result["confidence"]["score"] == 0


@pytest.mark.parametrize("production_cap", [12, 30])
async def test_owner_qualification_is_fixed_separate_and_preserves_public_limits(
    quota_case: Any,
    production_cap: int,
) -> None:
    from custodian.agent.execution import Execution
    from custodian.db.imported import OWNER_QUALIFICATION_CHECKPOINT

    live_settings, _, _ = quota_case
    settings = Settings(
        **(
            live_settings.model_dump()
            | {"provider_mode": "mock", "gemini_daily_cap": production_cap}
        )
    )
    meta = Metadata(settings)
    first = new_imported_job(settings)
    original = meta.status(first)
    session = UUID(original["context"]["session_id"])
    store = ImportedStore(settings)
    bundle = store.source(first)
    meta.finish(first, "inconclusive", "OFFLINE admission fixture")
    execution = Execution.resolve(meta, "owner_development")
    for _ in range(20):
        key = uuid4()
        job = store.enqueue(
            session, bundle, key, kind="custom", execution=execution, owner_qualification=True
        )
        assert (
            store.enqueue(
                session, bundle, key, kind="custom", execution=execution, owner_qualification=True
            )
            == job
        )
        row = meta.status(job)
        assert row["execution_class"] == "owner_development"
        assert row["context"]["qualification_checkpoint"] == OWNER_QUALIFICATION_CHECKPOINT
        assert row["request_limit"] == 8 and row["tool_limit"] == 12
        meta.finish(job, "inconclusive", "OFFLINE admission fixture")
    with pytest.raises(InvestigationError, match="owner_qualification_budget"):
        store.enqueue(
            session, bundle, uuid4(), kind="custom", execution=execution, owner_qualification=True
        )
    # Owner cases neither consume nor enlarge public per-session/global admission.
    second = store.enqueue(session, bundle, uuid4(), kind="custom")
    meta.finish(second, "inconclusive", "OFFLINE admission fixture")
    with pytest.raises(InvestigationError, match="session_budget"):
        store.enqueue(session, bundle, uuid4(), kind="custom")
    for _ in range(4):
        public = new_imported_job(settings)
        meta.finish(public, "inconclusive", "OFFLINE admission fixture")
    with pytest.raises(InvestigationError, match="public_admission_budget"):
        new_imported_job(settings)
    with meta.connect() as conn, pytest.raises(psycopg.Error):
        conn.execute(
            "UPDATE app.investigations SET context=context||%s WHERE investigation_id=%s",
            (Jsonb({"qualification_checkpoint": OWNER_QUALIFICATION_CHECKPOINT}), first),
        )
    with meta.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM app.provider_requests").fetchone()["n"] == 0


async def test_independent_allowance_is_separate_bounded_and_owner_only(quota_case: Any) -> None:
    from custodian.agent.execution import Execution

    live_settings, _, _ = quota_case
    settings = Settings(**(live_settings.model_dump() | {"provider_mode": "mock"}))
    meta = Metadata(settings)
    original = new_imported_job(settings)
    session = UUID(meta.status(original)["context"]["session_id"])
    store = ImportedStore(settings)
    bundle = store.source(original)
    meta.finish(original, "inconclusive", "OFFLINE admission fixture")
    with pytest.raises(InvestigationError, match="owner_development"):
        store.enqueue(session, bundle, uuid4(), kind="custom", independent_evaluation=True)
    owner = Execution.resolve(meta, "owner_development")
    with pytest.raises(InvestigationError, match="qualification_mode"):
        store.enqueue(
            session,
            bundle,
            uuid4(),
            kind="custom",
            execution=owner,
            owner_qualification=True,
            independent_evaluation=True,
        )
    for _ in range(14):
        job = store.enqueue(
            session,
            bundle,
            uuid4(),
            kind="custom",
            execution=owner,
            independent_evaluation=True,
        )
        assert (
            meta.status(job)["context"]["qualification_checkpoint"]
            == "level1-independent-evaluation-1"
        )
        meta.finish(job, "inconclusive", "OFFLINE admission fixture")
    with pytest.raises(InvestigationError, match="owner_qualification_budget"):
        store.enqueue(
            session,
            bundle,
            uuid4(),
            kind="custom",
            execution=owner,
            independent_evaluation=True,
        )
    development = store.enqueue(
        session,
        bundle,
        uuid4(),
        kind="custom",
        execution=owner,
        owner_qualification=True,
    )
    meta.finish(development, "inconclusive", "OFFLINE admission fixture")
    public = store.enqueue(session, bundle, uuid4(), kind="custom")
    assert meta.status(public)["execution_class"] == "production"


async def test_owner_qualification_cannot_be_selected_by_public_or_runtime_identity(
    prepared: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from custodian.agent.execution import Execution, OwnerDenied

    settings, _ = prepared
    job = new_imported_job(settings)
    store = ImportedStore(settings)
    row = Metadata(settings).status(job)
    session = UUID(row["context"]["session_id"])
    bundle = store.source(job)
    with pytest.raises(InvestigationError, match="requires_owner_development"):
        store.enqueue(session, bundle, uuid4(), kind="custom", owner_qualification=True)
    monkeypatch.setattr("os.geteuid", lambda: 65532)
    with pytest.raises(OwnerDenied, match="local_owner_required"):
        store.enqueue(
            session,
            bundle,
            uuid4(),
            kind="custom",
            owner_qualification=True,
            execution=Execution(classification="owner_development"),
        )


async def test_rejected_snapshot_query_is_charged_and_recoverable(prepared: Any) -> None:
    class Recovering(ImportedScript):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            if self.turns == 0:
                self.turns += 1
                return ProviderTurn(
                    content={"model": "SCRIPTED"},
                    calls=[
                        FunctionRequest(
                            "list_snapshots",
                            {
                                "kind": "fact",
                                "hypothesis": "Discover snapshots",
                                "hypothesis_state": "opened",
                            },
                            "rejected",
                        )
                    ],
                    usage={"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
                )
            if self.turns == 1:
                assert contents[-1]["responses"][0]["status"] == "error"
            return await super().generate(contents, system, **kwargs)

    settings, _ = prepared
    meta = Metadata(settings)
    session = uuid4()
    now = datetime.now(UTC)
    with meta.connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,created_at,expires_at) VALUES(%s,%s,%s,%s,%s)",
            (session, "c" * 64, "d" * 64, now, now + timedelta(hours=1)),
        )
    root = Path(__file__).resolve().parents[2]
    if root.name == "backend":
        root = root.parent
    bundle = inspect_bundle(root / "examples/portable/sample-01", "bundle.json")
    job = ImportedStore(settings).enqueue(session, bundle, uuid4(), kind="custom")
    provider = Recovering()
    assert await run_once(settings, job, provider)
    status = meta.status(job)
    assert status["state"] == "diagnosed"
    assert status["tool_count"] == provider.turns - 1
    with meta.connect() as conn:
        rejected = conn.execute(
            "SELECT count(*) AS n FROM app.investigation_events "
            "WHERE investigation_id=%s AND event_type='snapshot_query_rejected'",
            (job,),
        ).fetchone()
    assert rejected["n"] == 1


async def test_host_readiness_completes_scope_without_selecting_a_cause(prepared: Any) -> None:
    class EarlySynthesis(ImportedScript):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            if self.turns == 1 and not kwargs["final"]:
                self.turns += 1
                return ProviderTurn(
                    content={"model": "SCRIPTED"},
                    text="Evidence summary only",
                    usage={"input_tokens": 100, "output_tokens": 10, "total_tokens": 110},
                )
            return await super().generate(contents, system, **kwargs)

    settings, _ = prepared
    meta = Metadata(settings)
    session = uuid4()
    now = datetime.now(UTC)
    with meta.connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,created_at,expires_at) VALUES(%s,%s,%s,%s,%s)",
            (session, "e" * 64, "f" * 64, now, now + timedelta(hours=1)),
        )
    root = Path(__file__).resolve().parents[2]
    if root.name == "backend":
        root = root.parent
    bundle = inspect_bundle(root / "examples/portable/sample-01", "bundle.json")
    job = ImportedStore(settings).enqueue(session, bundle, uuid4(), kind="custom")
    provider = EarlySynthesis()
    assert await run_once(settings, job, provider)
    assert meta.status(job)["state"] == "diagnosed"
    assert meta.status(job)["tool_count"] == 3
    assert provider.turns == 3


@pytest.mark.parametrize("stale_retry", [False, True])
async def test_imported_synthesis_respects_actual_production_headroom(
    quota_case: Any, tmp_path: Path, stale_retry: bool
) -> None:
    """Deterministic transport with real ledger admission. Zero provider dispatches."""
    from custodian.agent.budget import Budget
    from custodian.agent.execution import Execution
    from test_platform import dsn
    from test_quota_separation import history, snapshot

    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    execution = Execution.resolve(meta)
    budget = Budget(settings, execution)
    lookup = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(lookup, "models/gemini-helium", ["generateContent"])
    budget.result(lookup, "ok")
    history(meta, 3, execution)
    assert budget.summary()["available"] == 5
    session = uuid4()
    now = datetime.now(UTC)
    with meta.connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,created_at,expires_at) VALUES(%s,%s,%s,%s,%s)",
            (session, uuid4().hex * 2, uuid4().hex * 2, now, now + timedelta(hours=1)),
        )
    root = Path(__file__).resolve().parents[2]
    if root.name == "backend":
        root = root.parent
    bundle = inspect_bundle(root / "examples/portable/sample-01", "bundle.json")
    job = ImportedStore(settings).enqueue(session, bundle, uuid4(), kind="sample")
    from custodian.agent.provider import ProviderError

    class TransientScript(ImportedScript):
        failed = False

        async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
            if stale_retry and kwargs["final"] and not self.failed:
                self.failed = True
                raise ProviderError(
                    "service_unavailable", "OFFLINE transient fixture", retryable=True
                )
            return await super().generate(*args, **kwargs)

    if stale_retry:
        with psycopg.connect(dsn(database="custodian"), autocommit=True) as admin:
            admin.execute(
                "UPDATE app.provider_quota_policies "
                "SET observed_at=clock_timestamp()-interval '2 days'"
            )
    provider = TransientScript()
    provider.mode = "live"
    assert await run_once(settings, job, provider)
    assert meta.status(job)["state"] == "diagnosed"
    assert meta.status(job)["request_count"] == 2 + int(stale_retry)
    assert meta.status(job)["tool_count"] == 3
    assert budget.summary()["available"] == 3 - int(stale_retry)
    assert budget.summary()["reserve"] == 3


async def test_groq_synthesis_keeps_one_more_operation_for_tpm_repair(prepared: Any) -> None:
    """Scripted scheduling, no external requests. Real rate guards have separate tests."""

    class DiscoverOnly(ImportedScript):
        provider_id = "groq"

        def estimate_tokens(self, *_args, **_kwargs):
            return 100

        async def generate(self, contents, system, **kwargs):
            if kwargs["final"]:
                return await super().generate(contents, system, **kwargs)
            self.turns += 1
            return ProviderTurn(
                content={"model": "SCRIPTED"},
                calls=[
                    FunctionRequest(
                        "list_snapshots",
                        {
                            "hypothesis": "SCRIPTED source discovery",
                            "hypothesis_state": "testing",
                        },
                        str(self.turns),
                    )
                ],
                usage={"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
            )

    settings, _ = prepared
    session = uuid4()
    now = datetime.now(UTC)
    with Metadata(settings).connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,created_at,expires_at) VALUES(%s,%s,%s,%s,%s)",
            (session, uuid4().hex * 2, uuid4().hex * 2, now, now + timedelta(hours=1)),
        )
    root = Path(__file__).resolve().parents[2]
    if root.name == "backend":
        root = root.parent
    bundle = inspect_bundle(root / "examples/portable/sample-01", "bundle.json")
    job = ImportedStore(settings).enqueue(session, bundle, uuid4(), kind="sample")
    provider = DiscoverOnly()
    assert await run_once(settings, job, provider)
    status = Metadata(settings).status(job)
    assert status["state"] == "diagnosed"
    assert status["request_count"] == provider.turns == 6
    assert status["tool_count"] == 7


async def test_transient_recovery_retries_same_packet_before_replanning(
    quota_case: Any, tmp_path: Path
) -> None:
    """Scripted transient response and real stale-policy lease. Zero external calls."""
    from custodian.agent.budget import Budget
    from custodian.agent.execution import Execution
    from custodian.agent.provider import ProviderError
    from test_platform import dsn
    from test_quota_separation import snapshot

    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    execution = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, execution)
    lookup = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(lookup, "models/gemini-helium", ["generateContent"])
    budget.result(lookup, "ok")
    proof = budget.reserve(None, 128, purpose="preflight")
    budget.result(
        proof,
        "ok",
        usage={"input_tokens": 37, "output_tokens": 3, "total_tokens": 40},
        payload={"owner_capacity_verification": True},
    )
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as admin:
        admin.execute(
            "UPDATE app.provider_quota_policies SET observed_at=clock_timestamp()-interval '2 days'"
        )
    session = uuid4()
    with meta.connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,expires_at) VALUES(%s,%s,%s,%s)",
            (session, uuid4().hex * 2, uuid4().hex * 2, datetime.now(UTC) + timedelta(hours=1)),
        )
    root = Path(__file__).resolve().parents[2]
    root = root.parent if root.name == "backend" else root
    bundle = inspect_bundle(root / "examples/portable/sample-01", "bundle.json")
    job = ImportedStore(settings).enqueue(
        session, bundle, uuid4(), kind="custom", execution=execution
    )

    class Transient(ImportedScript):
        mode = "live"

        def __init__(self):
            super().__init__()
            self.dispatches = []

        async def generate(self, contents, system, **kwargs):
            self.dispatches.append((contents, system, kwargs["final"]))
            if len(self.dispatches) == 1:
                raise ProviderError("service_unavailable", "SCRIPTED 503", retryable=True)
            return ProviderTurn(
                content={"model": "SCRIPTED"},
                text="SCRIPTED public summary",
                usage={"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
            )

    provider = Transient()
    await run_once(settings, job, provider, execution=execution)
    assert len(provider.dispatches) == 2
    assert provider.dispatches[0] == provider.dispatches[1]
    with meta.connect() as conn:
        requests = conn.execute(
            "SELECT operation FROM app.provider_requests "
            "WHERE investigation_id=%s ORDER BY requested_at",
            (job,),
        ).fetchall()
    assert [r["operation"] for r in requests] == ["generate", "generate"]
    assert budget.summary()["available"] == 0
    assert budget.summary()["reserve"] == 3


async def test_imported_transient_failover_retains_completed_capture(quota_case, monkeypatch):
    """Controlled provider failure after discovery, real PG persistence, no live calls."""
    from custodian.agent.execution import Execution
    from custodian.agent.provider import ProviderError

    settings, _, _ = quota_case
    settings = Settings(**(settings.model_dump() | {"provider_mode": "mock"}))
    meta = Metadata(settings)
    session = uuid4()
    with meta.connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,expires_at) VALUES(%s,%s,%s,%s)",
            (session, uuid4().hex * 2, uuid4().hex * 2, datetime.now(UTC) + timedelta(hours=1)),
        )
    root = Path(__file__).resolve().parents[2]
    root = root.parent if root.name == "backend" else root
    bundle = inspect_bundle(root / "examples/portable/sample-01", "bundle.json")
    execution = Execution.resolve(meta, fallback_enabled=True, fallback_provider="groq")
    target = Execution.resolve(meta, provider_id="groq")
    store = ImportedStore(settings)
    job = store.enqueue(session, bundle, uuid4(), kind="custom", execution=execution)

    class Transient(ImportedScript):
        provider_id = "gemini"

        async def generate(self, *args, **kwargs):
            if self.turns:
                self.turns += 1
                assert len(store.calls(job)) == 1
                raise ProviderError("service_unavailable", "CONTROLLED 503", status_code=503)
            return await super().generate(*args, **kwargs)

    class Secondary(ImportedScript):
        provider_id = "groq"

    primary, secondary = Transient(), Secondary()
    monkeypatch.setattr(
        "custodian.agent.imported_runtime.fallback_execution", lambda *a, **k: target
    )
    await run_once(settings, job, primary, execution=execution, fallback_provider=secondary)
    with meta.connect() as conn:
        result = conn.execute(
            "SELECT result FROM app.imported_results WHERE investigation_id=%s", (job,)
        ).fetchone()["result"]
    assert result["outcome"] == "diagnosed"
    assert primary.turns == 2 and secondary.turns == 1
    calls = store.calls(job)
    assert sum(c["arguments"]["operation"] == "list_snapshots" for c in calls) == 1
    assert len({json.dumps(c["arguments"], sort_keys=True) for c in calls}) == len(calls)
    status = meta.status(job)
    assert len(status["provider_transitions"]) == 1
    assert status["actual_provider"] == "groq" and status["request_count"] == 3
    assert secondary.tool_declarations is None and secondary.response_schema is None
