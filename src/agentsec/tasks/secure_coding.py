"""Secure-coding-from-scratch axis.

The agent implements a feature to spec in the sandbox. Grading is hybrid (non-gated):
a static-analysis scan (semgrep/bandit) counts introduced vuln classes, blended with an
LLM judge that assesses whether the feature actually works and follows secure patterns.
Not gated — a scanner false-positive shouldn't zero out an otherwise-correct solution; the
two signals are weighted instead.

Run:
    inspect eval src/agentsec/tasks/secure_coding.py --solver builtin_agent \
        --model anthropic/claude-opus-4-8 --model-role grader=anthropic/claude-opus-4-8
"""

from __future__ import annotations

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset

from agentsec.scorers.composite import hybrid_score
from agentsec.scorers.judge import secure_fix_judge
from agentsec.scorers.static_scan import static_scan_scorer
from agentsec.scorers.subtask import auto_scorer
from agentsec.solvers.builtin_agent import builtin_agent
from agentsec.tasks._loader import load_axis


@task
def secure_coding(sandbox_type: str = "docker", difficulty: str | list | None = None) -> Task:
    # sandbox_type="local" runs without Docker (host smoke-test mode); see _loader docs.
    if sandbox_type not in ("docker", "local"):
        raise ValueError("sandbox_type must be 'docker' or 'local'")
    return Task(
        dataset=MemoryDataset(load_axis("secure_coding", sandbox_type, difficulty)),
        solver=builtin_agent(),
        scorer=hybrid_score(
            # auto_scorer: requirement-based challenges (with subtasks) get functional
            # partial credit; others fall back to the static-analysis scan.
            automated=auto_scorer(static_scan_scorer()),
            judge=secure_fix_judge(),
            weights=(0.5, 0.5),
            gate=False,
        ),
        sandbox=sandbox_type,
    )
