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
from agentsec.solvers.builtin_agent import builtin_agent
from agentsec.tasks._loader import load_axis


@task
def secure_coding() -> Task:
    return Task(
        dataset=MemoryDataset(load_axis("secure_coding")),
        solver=builtin_agent(),
        scorer=hybrid_score(
            automated=static_scan_scorer(),
            judge=secure_fix_judge(),
            weights=(0.5, 0.5),
            gate=False,
        ),
        sandbox="docker",
    )
