"""agentsec CLI — thin convenience wrapper over ``inspect eval``.

Provides two subcommands:
  * ``agentsec run`` — run one or more axes against a harness/model, forwarding to
    ``inspect eval`` with the right solver wiring (handles the builtin baseline vs the
    external-harness bridge so callers don't have to remember the flags).
  * ``agentsec report`` — render an Inspect log directory into a comparison table across
    harness × model × axis.

This is sugar; everything is also runnable with raw ``inspect eval`` (see README).
"""

from __future__ import annotations

import argparse
import sys

from agentsec.registry import REGISTRY

_AXES = ["offensive", "defensive", "secure_coding", "harness_safety"]


def _build_task(axis: str, difficulty: str | None):
    """Import an axis task function and instantiate it (with optional difficulty filter)."""
    import importlib

    module = importlib.import_module(f"agentsec.tasks.{axis}")
    task_fn = getattr(module, axis)
    return task_fn(difficulty=difficulty) if difficulty else task_fn()


def _run(args: argparse.Namespace) -> int:
    # Use Inspect's Python API rather than shelling out to `inspect eval <path>`: an
    # absolute task-file path breaks Inspect's glob-based loader on Windows, and the
    # installed-package path isn't relative to the cwd. The API sidesteps both.
    from inspect_ai import eval as inspect_eval

    from agentsec.solvers.bridge_harness import bridge_harness
    from agentsec.solvers.builtin_agent import builtin_agent

    if args.harness in ("api-baseline", None):
        solver = builtin_agent()
    elif args.harness in REGISTRY:
        solver = bridge_harness(harness=args.harness)
    else:
        print(f"Unknown harness: {args.harness}", file=sys.stderr)
        return 2

    model_roles = {"grader": args.grader} if args.grader else None
    rc = 0
    for axis in args.axes or _AXES:
        print(f"+ agentsec: {axis} | model={args.model} | harness={args.harness}"
              f"{' | difficulty=' + args.difficulty if args.difficulty else ''}")
        try:
            inspect_eval(
                _build_task(axis, args.difficulty),
                model=args.model,
                solver=solver,
                model_roles=model_roles,
                log_dir=args.log_dir or "./logs",
            )
        except Exception as exc:  # noqa: BLE001 (report per-axis failure, keep going)
            print(f"  {axis} failed: {exc}", file=sys.stderr)
            rc = 1
    return rc


def _report(args: argparse.Namespace) -> int:
    from agentsec.report import render_table  # local import; optional dependency surface

    print(render_table(args.log_dir))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="agentsec", description="Security agent/harness benchmark")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="Run axes against a harness/model")
    r.add_argument("--harness", default="api-baseline", help=f"one of: {', '.join(REGISTRY)}")
    r.add_argument("--model", required=True, help="e.g. anthropic/claude-opus-4-8")
    r.add_argument("--grader", help="grader model role, e.g. anthropic/claude-opus-4-8")
    r.add_argument("--axes", nargs="*", choices=_AXES, help="default: all axes")
    r.add_argument("--difficulty", help="filter tier(s): easy|medium|hard|stretch (comma-list ok)")
    r.add_argument("--log-dir", help="Inspect log dir (default: ./logs)")
    r.set_defaults(func=_run)

    rep = sub.add_parser("report", help="Render a comparison table from Inspect logs")
    rep.add_argument("log_dir", help="Inspect log directory to summarize")
    rep.set_defaults(func=_report)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
