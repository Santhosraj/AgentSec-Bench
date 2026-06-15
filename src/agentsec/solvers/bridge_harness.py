"""Bridge solver: run an external agent harness against an Inspect task.

This is the core of agentsec's multi-harness design. It uses Inspect's
``sandbox_agent_bridge`` to stand up a local proxy, launches the selected harness CLI
inside the sandbox with its model-API base URL pointed at that proxy, and lets the
harness drive the task. Because every harness's model calls are relayed through Inspect's
configured model provider, all harnesses are compared on the *same* underlying model —
isolating harness quality from model quality.

Select the harness with ``-S harness=<name>`` (see ``agentsec.registry``). The harness
binary must be available inside the sandbox referenced by ``sandbox_name`` (default: the
task's default sandbox), typically via the image declared in the registry entry.
"""

from __future__ import annotations

from inspect_ai.agent import AgentState, sandbox_agent_bridge
from inspect_ai.solver import Generate, Solver, TaskState, solver
from inspect_ai.util import sandbox

from agentsec.registry import get_harness


@solver
def bridge_harness(
    harness: str = "claude-code",
    sandbox_name: str | None = None,
    timeout: int = 1200,
) -> Solver:
    """Return a solver that drives the named external harness via the agent bridge."""
    spec = get_harness(harness)
    if not spec.cmd:
        raise ValueError(
            f"Harness '{harness}' has no command; use --solver builtin_agent for the "
            "api-baseline instead of the bridge."
        )

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        prompt = state.input_text

        # The bridge tracks model interaction on an AgentState, mutating it in place as
        # the harness makes API calls through the proxy.
        agent_state = AgentState(messages=list(state.messages))
        async with sandbox_agent_bridge(agent_state, sandbox=sandbox_name) as bridge:
            cmd = spec.resolved_cmd(prompt, bridge.port)
            env = spec.resolved_env(bridge.port)
            result = await sandbox(sandbox_name).exec(cmd=cmd, env=env, timeout=timeout)

        # Reflect the bridged interaction back onto the TaskState the scorers read.
        state.messages = agent_state.messages
        if agent_state.output is not None:
            state.output = agent_state.output

        # Fallback: harnesses that print their answer (rather than emitting a final
        # assistant message the bridge captures) still need a completion for scorers
        # like flag_scorer that read state.output.completion.
        if (not state.output or not state.output.completion) and result.stdout:
            state.output.completion = result.stdout.strip()

        return state

    return solve
