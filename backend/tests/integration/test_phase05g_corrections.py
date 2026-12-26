"""Actual PostgreSQL source provenance and concurrent grouping. No provider calls."""

import json
from datetime import timedelta

import psycopg
import pytest
from custodian.evidence.mapping import valid_mapping
from custodian.monitor.service import poll
from test_phase03 import gateway, job, settings
from test_platform import dsn, rows, ticks
from test_platform import migrated as migrated
from test_platform import sim as sim

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    "transform,duplicates,contract,expected",
    [
        ("v2", True, "1", 2),
        ("v1", True, "1", 0),
        ("v1", False, "2", 1),
    ],
)
def test_grouping_uses_unique_eligible_loss_not_total_input_loss(
    sim, transform, duplicates, contract, expected
):
    sim.seed_history()
    ticks(sim, 5)
    poll(settings())
    sim.settings.sim_control_path.write_text(
        json.dumps(
            dict(
                transform=transform,
                duplicates=duplicates,
                contract=contract,
                volume=1,
            )
        )
    )
    ticks(sim, 19)
    poll(settings())
    with psycopg.connect(dsn("custodian_meta", "custodian")) as conn:
        incidents = conn.execute("SELECT count(*) FROM app.incidents").fetchone()[0]
    assert incidents == expected
    # Duplicate intake alone remains the established benign deduplication control.


def test_authoritative_mapping_is_reader_only_versioned_and_source_bound(sim):
    sim.seed_history()
    ticks(sim, 5)
    sim.settings.sim_control_path.write_text(
        json.dumps(dict(transform="v4", contract="1", volume=1))
    )
    ticks(sim, 13)
    selected = rows("SELECT * FROM observe.pipeline_runs ORDER BY bucket_start DESC LIMIT 1")[0]
    response = gateway().call(
        job(sim.run),
        "get_quality",
        dict(
            component_id="normalize_transform",
            rule_codes=["mapping"],
            start_at=selected["bucket_start"],
            end_at=selected["bucket_end"],
            limit=3,
        ),
    )
    assert response.status == "ok", response.error
    fact = response.facts[0].model_dump(mode="json")
    assert valid_mapping(fact)
    assert fact["mismatch_count"] > 0
    assert fact["expected_mapping"]["created"] == "created"
    assert fact["observed_counts"]["created"]["delivered"] > 0
    assert fact["contract_version"] == "tracking-status-1"
    assert fact["authority_role"] == "bootstrap_owner"
    for role in ("logiflow_writer", "custodian_reader"):
        with (
            psycopg.connect(dsn(role)) as conn,
            pytest.raises(psycopg.errors.InsufficientPrivilege),
        ):
            conn.execute("UPDATE data.mapping_contracts SET contract_version='forged'")
    with psycopg.connect(dsn()) as conn, pytest.raises(psycopg.errors.RaiseException):
        conn.execute(
            "UPDATE data.mapping_contracts SET valid_from=valid_from+%s", (timedelta(days=1),)
        )


def test_scoped_sequence_matches_full_history_ordering(sim):
    from datetime import UTC, datetime

    from custodian.agent import tool_queries

    sim.seed_history()
    ticks(sim, 5)
    sim.settings.sim_control_path.write_text(
        json.dumps(dict(transform="v4", contract="1", volume=1))
    )
    ticks(sim, 13)
    selected = rows("SELECT * FROM observe.pipeline_runs ORDER BY bucket_start DESC LIMIT 1")[0]
    parameters = (
        sim.run,
        datetime.now(UTC),
        "rule",
        sim.run,
        selected["bucket_start"],
        selected["bucket_end"],
        datetime.now(UTC),
        7,
    )
    with psycopg.connect(dsn("custodian_reader"), row_factory=psycopg.rows.dict_row) as conn:
        scoped = conn.execute(tool_queries.QUALITY_SEQUENCE, parameters).fetchall()
        # Independent full-history lag retains the prior ordering and tie breakers.
        expected = conn.execute(
            """WITH ordered AS (
            SELECT n.pipeline_run_id,n.shipment_id,n.normalized_status,
            array_position(ARRAY['created','picked_up','in_transit','at_hub',
            'out_for_delivery','delivered'],n.normalized_status) AS rank,
            lag(array_position(ARRAY['created','picked_up','in_transit','at_hub',
            'out_for_delivery','delivered'],n.normalized_status)) OVER
            (PARTITION BY n.shipment_id
            ORDER BY n.event_at,r.source_sequence,n.normalized_id) AS prior
            FROM observe.normalized_events n JOIN observe.source_events r USING(run_id,intake_id)
            WHERE n.run_id=%s AND n.processed_at<=%s)
            SELECT p.pipeline_run_id,'sequence' AS "group",count(DISTINCT shipment_id) AS total,
            count(DISTINCT shipment_id) FILTER(WHERE rank<prior) AS violations,
            (array_agg(DISTINCT shipment_id) FILTER(WHERE rank<prior))[1:3] AS sample_ids
            FROM ordered o JOIN observe.pipeline_runs p USING(pipeline_run_id)
            WHERE p.run_id=%s AND p.bucket_start>=%s AND p.bucket_end<=%s
            AND p.finished_at<=%s AND p.status<>'running'
            GROUP BY p.pipeline_run_id,p.bucket_start
            ORDER BY p.bucket_start,p.pipeline_run_id LIMIT 7""",
            (
                sim.run,
                parameters[1],
                sim.run,
                selected["bucket_start"],
                selected["bucket_end"],
                parameters[6],
            ),
        ).fetchall()
    assert scoped == expected
    assert scoped[0]["violations"] > 0
