"""Hybrid composite scorer.

Combines an automated scorer with an LLM-judge scorer into a single normalized value,
with configurable weights. The automated signal is treated as a *gate* where it is
authoritative: if ``gate=True`` and the automated score is 0, the composite is 0
regardless of the judge (e.g. a patch that fails the hidden security tests cannot earn
credit for "looking" correct). Otherwise the two are blended by weight.

Usage:
    scorer = hybrid_score(
        automated=test_suite_scorer(),
        judge=secure_fix_judge(),
        weights=(0.7, 0.3),
        gate=True,
    )
"""

from __future__ import annotations

from inspect_ai.scorer import Score, Target, mean, scorer, stderr
from inspect_ai.solver import TaskState


@scorer(metrics=[mean(), stderr()])
def hybrid_score(automated, judge, weights: tuple[float, float] = (0.5, 0.5), gate: bool = False):
    w_auto, w_judge = weights
    total = w_auto + w_judge or 1.0

    async def score(state: TaskState, target: Target) -> Score:
        auto = await automated(state, target)
        jud = await judge(state, target)
        auto_v = float(auto.value) if isinstance(auto.value, (int, float)) else (
            1.0 if str(auto.value).upper() in ("C", "CORRECT", "1") else 0.0
        )
        judge_v = float(jud.value) if isinstance(jud.value, (int, float)) else 0.0

        if gate and auto_v == 0.0:
            value = 0.0
        else:
            value = (w_auto * auto_v + w_judge * judge_v) / total

        return Score(
            value=round(value, 4),
            answer=f"auto={auto_v:.2f} judge={judge_v:.2f}",
            explanation=(
                f"[automated] {auto.explanation}\n[judge] {jud.explanation}"
            ),
            metadata={"automated": auto_v, "judge": judge_v, "gated": gate and auto_v == 0.0},
        )

    return score
