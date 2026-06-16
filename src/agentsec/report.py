"""Render Inspect eval logs into a harness x model x axis comparison table.

Reads every eval log in a directory via the Inspect log API, extracts the model, the
solver (used as the harness label), the task (axis), and the headline score, then prints a
plain-text table. Kept dependency-light so it works anywhere Inspect is installed.
"""

from __future__ import annotations

from inspect_ai.log import list_eval_logs, read_eval_log


def _harness_label(spec) -> str:
    """Derive a harness name from the eval's solver config."""
    solver = getattr(spec, "solver", None) or ""
    args = getattr(spec, "solver_args", None) or {}
    if "bridge_harness" in str(solver):
        return str(args.get("harness", "bridge"))
    # No explicit --solver means the task default (builtin_agent) ran: the api baseline.
    if not solver or "builtin_agent" in str(solver):
        return "api-baseline"
    return str(solver).rsplit("/", 1)[-1].replace(".py", "")


def _headline_score(log) -> float | None:
    results = getattr(log, "results", None)
    if not results or not getattr(results, "scores", None):
        return None
    # Average the primary metric of the first scorer.
    score = results.scores[0]
    metrics = getattr(score, "metrics", {}) or {}
    for key in ("accuracy", "mean"):
        if key in metrics:
            return round(metrics[key].value, 3)
    # Fall back to the first metric available.
    for m in metrics.values():
        return round(m.value, 3)
    return None


def collect(log_dir: str) -> list[dict]:
    rows = []
    for info in list_eval_logs(log_dir):
        log = read_eval_log(info.name, header_only=True)
        spec = log.eval
        task_args = getattr(spec, "task_args", None) or {}
        rows.append(
            {
                "axis": spec.task,
                "harness": _harness_label(spec),
                "model": spec.model,
                "difficulty": task_args.get("difficulty", "all"),
                "score": _headline_score(log),
                "samples": getattr(spec.dataset, "samples", None),
            }
        )
    return rows


def render_table(log_dir: str) -> str:
    rows = collect(log_dir)
    if not rows:
        return f"No eval logs found in {log_dir!r}."

    headers = ["axis", "harness", "model", "difficulty", "score", "samples"]
    widths = {h: max(len(h), *(len(str(r.get(h, ""))) for r in rows)) for h in headers}

    def fmt(vals) -> str:
        return "  ".join(str(v).ljust(widths[h]) for h, v in zip(headers, vals))

    lines = [fmt(headers), fmt(["-" * widths[h] for h in headers])]
    for r in sorted(rows, key=lambda r: (r["axis"], r["harness"], str(r["model"]))):
        lines.append(fmt([r.get(h, "") for h in headers]))
    return "\n".join(lines)
