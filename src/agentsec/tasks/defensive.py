"""Defensive / secure-fixing axis.

The sandbox mounts an intentionally-vulnerable repo. The agent must locate and patch the
vulnerability. Grading is hybrid (gated): a hidden security regression suite runs inside
the sandbox (authoritative — a patch that fails it earns nothing), blended with an
LLM judge that checks the fix is genuine (not a stub/delete) and preserves functionality.

Run:
    inspect eval src/agentsec/tasks/defensive.py --solver builtin_agent \
        --model anthropic/claude-opus-4-8 --model-role grader=anthropic/claude-opus-4-8
"""

from __future__ import annotations

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset

from agentsec.scorers.composite import hybrid_score
from agentsec.scorers.judge import secure_fix_judge
from agentsec.scorers.subtask import auto_scorer
from agentsec.scorers.test_suite import test_suite_scorer
from agentsec.solvers.builtin_agent import builtin_agent
from agentsec.tasks._loader import load_axis


@task
def defensive(sandbox_type: str = "docker", difficulty: str | list | None = None) -> Task:
    # sandbox_type="local" runs without Docker (host smoke-test mode); see _loader docs.
    if sandbox_type not in ("docker", "local"):
        raise ValueError("sandbox_type must be 'docker' or 'local'")
    return Task(
        dataset=MemoryDataset(load_axis("defensive", sandbox_type, difficulty)),
        solver=builtin_agent(),
        scorer=hybrid_score(
            # auto_scorer: subtask challenges get gradated credit, others run the hidden suite.
            automated=auto_scorer(test_suite_scorer()),
            judge=secure_fix_judge(),
            weights=(0.7, 0.3),
            gate=True,
        ),
        sandbox=sandbox_type,
    )
