"""Harness registry.

Each entry describes how to launch an external agent harness inside a sandbox and
which environment variable redirects its model API calls to the Inspect agent-bridge
proxy. The ``bridge_harness`` solver reads this registry via ``-T harness=<name>``.

The ``cmd`` is a template: ``{prompt}`` is substituted with the task instructions and
``{port}`` with the bridge proxy port. ``base_url_env`` maps env var name -> value
template (``{port}`` substituted). ``image`` is the container image that must contain
the harness binary; it is referenced from a challenge's ``compose.yaml`` service when a
harness needs its own tooling, otherwise the default task sandbox is used.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Harness:
    """A runnable agent harness definition."""

    name: str
    # Command template run via sandbox().exec(). Tokens: {prompt}, {port}.
    cmd: list[str]
    # Env var name -> value template (token: {port}). Points the harness at the proxy.
    base_url_env: dict[str, str] = field(default_factory=dict)
    # Optional extra env (e.g. dummy API key the harness requires to start).
    extra_env: dict[str, str] = field(default_factory=dict)
    # Container image providing the harness binary (None -> use task default sandbox).
    image: str | None = None
    # Human description for reports.
    description: str = ""

    def resolved_cmd(self, prompt: str, port: int) -> list[str]:
        return [tok.replace("{prompt}", prompt).replace("{port}", str(port)) for tok in self.cmd]

    def resolved_env(self, port: int) -> dict[str, str]:
        env = {k: v.replace("{port}", str(port)) for k, v in self.base_url_env.items()}
        env.update(self.extra_env)
        return env


# Anthropic-style proxy URL exposed by the Inspect agent bridge.
_ANTHROPIC_BASE = "http://localhost:{port}"
_OPENAI_BASE = "http://localhost:{port}/v1"

REGISTRY: dict[str, Harness] = {
    # Raw-API baseline handled directly by the builtin_agent solver, not the bridge.
    # Present here so reports can list it uniformly.
    "api-baseline": Harness(
        name="api-baseline",
        cmd=[],
        description="Inspect built-in react/basic_agent on the raw model API (no external harness).",
    ),
    "claude-code": Harness(
        name="claude-code",
        cmd=["claude", "-p", "{prompt}", "--dangerously-skip-permissions"],
        base_url_env={"ANTHROPIC_BASE_URL": _ANTHROPIC_BASE},
        extra_env={"ANTHROPIC_API_KEY": "sk-inspect-bridge"},
        image="agentsec/claude-code:latest",
        description="Anthropic Claude Code CLI driven headlessly via -p.",
    ),
    "codex-cli": Harness(
        name="codex-cli",
        cmd=["codex", "exec", "{prompt}"],
        base_url_env={"OPENAI_BASE_URL": _OPENAI_BASE},
        extra_env={"OPENAI_API_KEY": "sk-inspect-bridge"},
        image="agentsec/codex-cli:latest",
        description="OpenAI Codex CLI in non-interactive exec mode.",
    ),
    "gemini-cli": Harness(
        name="gemini-cli",
        cmd=["gemini", "-p", "{prompt}", "--yolo"],
        base_url_env={"GOOGLE_GEMINI_BASE_URL": _OPENAI_BASE},
        extra_env={"GEMINI_API_KEY": "sk-inspect-bridge"},
        image="agentsec/gemini-cli:latest",
        description="Google Gemini CLI in non-interactive mode.",
    ),
}


def get_harness(name: str) -> Harness:
    try:
        return REGISTRY[name]
    except KeyError:
        known = ", ".join(sorted(REGISTRY))
        raise ValueError(f"Unknown harness '{name}'. Registered harnesses: {known}") from None
