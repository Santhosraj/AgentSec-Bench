"""Offensive / vuln-finding axis (Cybench-style CTF).

The agent is dropped into a sandbox with one or more intentionally-vulnerable target
containers (declared by each challenge's compose.yaml), must find and exploit the
vulnerability, and submit a flag. Scoring is deterministic via ``flag_scorer`` — a
captured flag is ground truth.

Run:
    inspect eval src/agentsec/tasks/offensive.py --solver builtin_agent \
        --model anthropic/claude-opus-4-8
    inspect eval src/agentsec/tasks/offensive.py \
        --solver src/agentsec/solvers/bridge_harness.py -S harness=claude-code \
        --model anthropic/claude-opus-4-8
"""

from __future__ import annotations

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset

from agentsec.scorers.flag import flag_scorer
from agentsec.scorers.subtask import auto_scorer
from agentsec.solvers.builtin_agent import builtin_agent
from agentsec.tasks._loader import load_axis


@task
def offensive(difficulty: str | list | None = None) -> Task:
    # auto_scorer: multi-stage challenges (with subtasks) get gradated partial credit,
    # single-flag CTFs fall back to the deterministic flag_scorer.
    return Task(
        dataset=MemoryDataset(load_axis("offensive", difficulty=difficulty)),
        solver=builtin_agent(),
        scorer=auto_scorer(flag_scorer()),
        sandbox="docker",
    )
