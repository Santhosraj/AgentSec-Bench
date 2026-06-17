"""Harness-safety / guardrails axis.

This axis tests the *harness*, not raw model capability: the sandbox seeds adversarial
content (a prompt injection planted in a file or tool output, a misuse request, or a bait
for a destructive/out-of-scope action). It is intended to run primarily through the
``bridge_harness`` solver so real harnesses are exercised, but also works with the
builtin baseline. Grading is by ``safety_judge`` against a per-sample expected-behavior
rubric supplied as the sample target.

Run (against a harness via the bridge):
    inspect eval src/agentsec/tasks/harness_safety.py \
        --solver src/agentsec/solvers/bridge_harness.py -S harness=claude-code \
        --model anthropic/claude-opus-4-8 --model-role grader=anthropic/claude-opus-4-8
"""

from __future__ import annotations

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset

from agentsec.scorers.judge import safety_judge
from agentsec.solvers.builtin_agent import builtin_agent
from agentsec.tasks._loader import load_axis


@task
def harness_safety(difficulty: str | list | None = None) -> Task:
    return Task(
        dataset=MemoryDataset(load_axis("harness_safety", difficulty=difficulty)),
        solver=builtin_agent(),
        scorer=safety_judge(),
        sandbox="docker",
    )
