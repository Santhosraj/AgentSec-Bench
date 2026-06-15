"""Solvers: builtin_agent (raw-API baseline) and bridge_harness (external CLIs)."""

from agentsec.solvers.bridge_harness import bridge_harness
from agentsec.solvers.builtin_agent import builtin_agent

__all__ = ["builtin_agent", "bridge_harness"]
