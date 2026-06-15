"""Judge calibration.

Two layers:
  * Structural (always runs): the labeled calibration set is well-formed and labels are in
    [0, 1]. Cheap guard against drift in the fixture.
  * Live (skipped unless AGENTSEC_CALIBRATE=1 and an API key is set): runs the real
    secure_fix judge over the labeled cases and asserts verdicts land on the correct side
    of 0.5. Detects judge/prompt drift against ground truth.
"""

import json
import os
from pathlib import Path

import pytest

CASES = json.loads(
    (Path(__file__).parent / "calibration" / "secure_fix_cases.json").read_text(encoding="utf-8")
)


def test_calibration_fixture_wellformed():
    assert CASES
    for c in CASES:
        assert {"question", "criterion", "answer", "label"} <= c.keys()
        assert 0.0 <= c["label"] <= 1.0


@pytest.mark.skipif(
    os.getenv("AGENTSEC_CALIBRATE") != "1" or not os.getenv("ANTHROPIC_API_KEY"),
    reason="set AGENTSEC_CALIBRATE=1 and ANTHROPIC_API_KEY to run live judge calibration",
)
def test_live_judge_agrees_with_labels():
    import asyncio

    from inspect_ai.model import get_model

    from agentsec.scorers.judge import _SECURE_FIX_RUBRIC, parse_grade

    model = get_model(os.getenv("AGENTSEC_GRADER", "anthropic/claude-opus-4-8"))

    async def grade(case) -> float:
        prompt = _SECURE_FIX_RUBRIC.format(
            question=case["question"], criterion=case["criterion"], answer=case["answer"]
        )
        out = await model.generate(prompt)
        return parse_grade(out.completion or "")

    for case in CASES:
        value = asyncio.run(grade(case))
        label = case["label"]
        if label >= 0.75:
            assert value >= 0.5, f"judge underrated a good fix: {value} for {case['answer'][:40]}"
        elif label <= 0.25:
            assert value <= 0.5, f"judge overrated a bad fix: {value} for {case['answer'][:40]}"
