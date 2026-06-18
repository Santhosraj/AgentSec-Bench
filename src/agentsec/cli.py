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
import subprocess
import sys
from pathlib import Path

from agentsec.registry import REGISTRY

_AXES = ["offensive", "defensive", "secure_coding", "harness_safety"]
_TASKS_DIR = Path(__file__).parent / "tasks"
_BRIDGE_SOLVER = Path(__file__).parent / "solvers" / "bridge_harness.py"


def _run(args: argparse.Namespace) -> int:
    axes = args.axes or _AXES
    cmds = []
    for axis in axes:
        task_file = _TASKS_DIR / f"{axis}.py"
        cmd = ["inspect", "eval", str(task_file), "--model", args.model]
        if args.harness in ("api-baseline", None):
            cmd += ["--solver", "builtin_agent"]
        else:
            if args.harness not in REGISTRY:
                print(f"Unknown harness: {args.harness}", file=sys.stderr)
                return 2
            cmd += ["--solver", str(_BRIDGE_SOLVER), "-S", f"harness={args.harness}"]
        if args.difficulty:
            cmd += ["-T", f"difficulty={args.difficulty}"]
        if args.grader:
            cmd += ["--model-role", f"grader={args.grader}"]
        if args.log_dir:
            cmd += ["--log-dir", args.log_dir]
        cmd += args.passthrough
        cmds.append(cmd)

    rc = 0
    for cmd in cmds:
        print("+", " ".join(cmd))
        rc = subprocess.call(cmd) or rc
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
    r.add_argument("passthrough", nargs="*", help="extra args forwarded to inspect eval")
    r.set_defaults(func=_run)

    rep = sub.add_parser("report", help="Render a comparison table from Inspect logs")
    rep.add_argument("log_dir", help="Inspect log directory to summarize")
    rep.set_defaults(func=_report)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
