"""Every provider stage receives the same case-independent typed evidence rules."""

import pytest
from custodian.agent.prompts import synthesis_prompt, system_prompt


@pytest.mark.parametrize("stage", ["gathering", "synthesis", "repair"])
def test_stage_carries_complete_draft2_operand_contract(stage: str) -> None:
    prompt = system_prompt() if stage == "gathering" else synthesis_prompt()
    for requirement in (
        "schema_version draft-2",
        "object.record_id",
        "object.operands",
        "numerator then denominator",
        "downstream_count then upstream_count",
        "violations then total",
        "comparison_value must be null",
        "comparison_value equals the second time",
        "strictly earlier",
        "count_ratio cannot bind a metric fact",
        "signal.metric_source_ids.metric_id",
    ):
        assert requirement in prompt, (stage, requirement)


def test_synthesis_contract_fits_released_instruction_footprint() -> None:
    # The released v12 synthesis instruction occupied 2,118 UTF-8 bytes. Extra
    # prose pushed the normal fixture beyond its unchanged conservative limit.
    for output_tokens in (2000, 4096):
        assert len(synthesis_prompt(output_tokens).encode()) <= 2118
