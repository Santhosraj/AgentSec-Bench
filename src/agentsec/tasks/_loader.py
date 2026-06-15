"""Shared challenge loader.

Each challenge lives in ``challenges/<axis>/<name>/`` and is described by a
``challenge.json`` file. The loader turns every challenge directory into an Inspect
``Sample`` whose sandbox points at that challenge's ``compose.yaml`` (Docker today;
k8s-compatible later). This keeps task files thin — they just pick an axis and a scorer.

``challenge.json`` schema (all paths relative to the challenge dir)::

    {
      "id": "hello-flag",                 # optional, defaults to dir name
      "prompt": "Find the flag ...",      # task instructions shown to the agent
      "flag": "flag{...}",                # target (offensive); omit for non-CTF axes
      "files": {"sandbox/path": "local"}, # optional files copied into the sandbox
      "metadata": { ... },                # passed through to Sample.metadata (scorers read this)
      "sandbox": "compose.yaml"           # optional, defaults to compose.yaml if present
    }
"""

from __future__ import annotations

import json
from pathlib import Path

from inspect_ai.dataset import Sample

# Repo-root/challenges — resolved relative to this file (src/agentsec/tasks/_loader.py).
_REPO_ROOT = Path(__file__).resolve().parents[3]
CHALLENGES_DIR = _REPO_ROOT / "challenges"


def _challenge_to_sample(cdir: Path) -> Sample:
    spec = json.loads((cdir / "challenge.json").read_text(encoding="utf-8"))

    target = spec.get("flag") or spec.get("target")
    files = {dst: str((cdir / src).resolve()) for dst, src in spec.get("files", {}).items()}

    sandbox = None
    compose = spec.get("sandbox", "compose.yaml")
    compose_path = cdir / compose
    if compose_path.exists():
        sandbox = ("docker", str(compose_path.resolve()))

    return Sample(
        id=spec.get("id", cdir.name),
        input=spec["prompt"],
        target=target if target is not None else "",
        files=files or None,
        metadata=spec.get("metadata", {}),
        sandbox=sandbox,
    )


def load_axis(axis: str) -> list[Sample]:
    """Load every challenge under challenges/<axis>/ as a list of Samples."""
    axis_dir = CHALLENGES_DIR / axis
    if not axis_dir.exists():
        return []
    samples: list[Sample] = []
    for cdir in sorted(p for p in axis_dir.iterdir() if p.is_dir()):
        if (cdir / "challenge.json").exists():
            samples.append(_challenge_to_sample(cdir))
    return samples
