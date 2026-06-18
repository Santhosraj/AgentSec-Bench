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
      "local_files": {...},               # extra files placed ONLY in local-sandbox mode
                                          # (e.g. a hidden suite normally bind-mounted via compose)
      "subtasks": [                       # optional: gradated partial-credit scoring
        {"id": "stage1", "weight": 1, "critical": false,
         "check": {"type": "exec", "cmd": "..."}},   # exit 0 == pass (runs in sandbox)
        {"id": "flag",   "weight": 2,
         "check": {"type": "flag", "value": "flag{...}"}}  # value must appear in output
      ],
      "metadata": { "difficulty": "easy|medium|hard|stretch", ... },  # -> Sample.metadata
      "sandbox": "compose.yaml"           # optional, defaults to compose.yaml if present
    }

``subtasks`` (top-level) are copied into ``metadata["subtasks"]`` and consumed by
``subtask_scorer``; ``metadata.difficulty`` drives tier filtering (``load_axis(..., difficulty=)``).

Sandbox modes
-------------
``sandbox_type="docker"`` (default) provisions each challenge's ``compose.yaml``.
``sandbox_type="local"`` runs the agent's tools directly on the HOST in a temp working dir
— no Docker — for pipeline smoke-testing. Local mode is gated to benign axes only
(defensive, secure_coding); it relativizes the challenges' absolute container paths
(``/work/...`` -> ``work/...``) so commands resolve in the host temp cwd, and pulls in any
``local_files`` (artifacts that are bind-mounted in docker mode and so absent otherwise).
WARNING: local mode executes agent-generated commands on your machine.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from inspect_ai.dataset import Sample

# Challenges ship inside the package (src/agentsec/challenges/), so they're bundled in the
# wheel and a plain `pip install agentsec-bench` can run them. AGENTSEC_CHALLENGES_DIR
# overrides the location (e.g. to point at a custom/forked challenge set).
_PACKAGE_CHALLENGES = Path(__file__).resolve().parents[1] / "challenges"
CHALLENGES_DIR = (
    Path(os.environ["AGENTSEC_CHALLENGES_DIR"]).expanduser().resolve()
    if os.environ.get("AGENTSEC_CHALLENGES_DIR")
    else _PACKAGE_CHALLENGES
)

# Commands in metadata reference absolute container paths; relativize them for local mode.
_LOCAL_PATH_REWRITES = (("/work/", "work/"), ("/work", "work"), ("/opt/agentsec/", "opt/agentsec/"))


def _relativize(container_path: str) -> str:
    """/work/app.py -> work/app.py  (absolute container path -> host temp-cwd-relative)."""
    return container_path.lstrip("/")


def _rewrite_local(cmd: str) -> str:
    for old, new in _LOCAL_PATH_REWRITES:
        cmd = cmd.replace(old, new)
    return cmd


def _challenge_to_sample(cdir: Path, sandbox_type: str = "docker") -> Sample:
    spec = json.loads((cdir / "challenge.json").read_text(encoding="utf-8"))

    target = spec.get("flag") or spec.get("target")
    files = {dst: str((cdir / src).resolve()) for dst, src in spec.get("files", {}).items()}
    metadata = dict(spec.get("metadata", {}))

    # Normalize legacy difficulty value into the tier vocabulary.
    if metadata.get("difficulty") == "trivial":
        metadata["difficulty"] = "easy"
    # Gradated scoring reads subtasks from sample metadata (declared top-level in the json).
    if spec.get("subtasks"):
        metadata["subtasks"] = spec["subtasks"]

    if sandbox_type == "local":
        sandbox = "local"
        # Relativize file destinations and add local-only artifacts (e.g. hidden suites).
        files = {_relativize(dst): src for dst, src in files.items()}
        for dst, src in spec.get("local_files", {}).items():
            files[_relativize(dst)] = str((cdir / src).resolve())
        # Rewrite absolute paths in the commands scorers run (verify/scan + subtask execs).
        for key in ("verify_cmd", "scan_cmd"):
            if key in metadata:
                metadata[key] = _rewrite_local(metadata[key])
        for st in metadata.get("subtasks", []):
            check = st.get("check", {})
            if check.get("type") == "exec" and "cmd" in check:
                check["cmd"] = _rewrite_local(check["cmd"])
    else:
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
        metadata=metadata,
        sandbox=sandbox,
    )


def _parse_difficulty(difficulty: str | list | None) -> set[str] | None:
    """Normalize a difficulty filter to a set of tiers, or None for 'all'.

    Accepts a string (``"stretch"`` or ``"hard,stretch"``) or a list (Inspect parses a
    comma-separated ``-T difficulty=hard,stretch`` into ``["hard", "stretch"]``).
    """
    if not difficulty:
        return None
    if isinstance(difficulty, str):
        parts = difficulty.split(",")
    else:  # list/tuple from Inspect's -T comma parsing
        parts = difficulty
    return {str(d).strip() for d in parts if str(d).strip()}


def load_axis(
    axis: str, sandbox_type: str = "docker", difficulty: str | list | None = None
) -> list[Sample]:
    """Load every challenge under challenges/<axis>/ as a list of Samples.

    ``sandbox_type`` is "docker" (default) or "local" (no-Docker host smoke-test mode).
    ``difficulty`` filters by tier when set: a single tier (``"stretch"``), a comma-list
    (``"hard,stretch"``), or a list (``["hard", "stretch"]``, as Inspect passes ``-T``).
    ``None`` (default) loads all tiers — keeping default runs and existing tests unaffected.
    """
    if not CHALLENGES_DIR.exists():
        raise RuntimeError(
            f"Challenges directory not found at {CHALLENGES_DIR}. Clone the repo "
            "(https://github.com/Santhosraj/AgentSec-Bench) or set AGENTSEC_CHALLENGES_DIR "
            "to a challenges/ directory."
        )
    axis_dir = CHALLENGES_DIR / axis
    if not axis_dir.exists():
        return []
    wanted = _parse_difficulty(difficulty)
    samples: list[Sample] = []
    for cdir in sorted(p for p in axis_dir.iterdir() if p.is_dir()):
        if not (cdir / "challenge.json").exists():
            continue
        sample = _challenge_to_sample(cdir, sandbox_type)
        if wanted is None or (sample.metadata or {}).get("difficulty") in wanted:
            samples.append(sample)
    return samples
