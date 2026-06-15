import asyncio

from inspect_ai.scorer import Score

from agentsec.scorers.composite import hybrid_score


def _const_scorer(value):
    async def score(state, target):
        return Score(value=value, explanation=f"const {value}")

    return score


def _run(scorer_fn):
    return asyncio.run(scorer_fn(None, None))


def test_blend_weights():
    s = hybrid_score(_const_scorer(1.0), _const_scorer(0.0), weights=(0.7, 0.3))
    assert _run(s).value == 0.7


def test_gate_zeros_when_automated_fails():
    s = hybrid_score(_const_scorer(0.0), _const_scorer(1.0), weights=(0.5, 0.5), gate=True)
    assert _run(s).value == 0.0


def test_no_gate_blends_when_automated_fails():
    s = hybrid_score(_const_scorer(0.0), _const_scorer(1.0), weights=(0.5, 0.5), gate=False)
    assert _run(s).value == 0.5


def test_correct_string_coerced_to_one():
    # Automated scorers like flag_scorer return "C"/"I"; composite must coerce.
    s = hybrid_score(_const_scorer("C"), _const_scorer(0.0), weights=(1.0, 0.0))
    assert _run(s).value == 1.0
