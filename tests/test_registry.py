import pytest

from agentsec.registry import get_harness


def test_known_harness_resolves():
    h = get_harness("claude-code")
    assert h.name == "claude-code"
    assert h.image


def test_unknown_harness_raises():
    with pytest.raises(ValueError):
        get_harness("does-not-exist")


def test_cmd_and_env_substitution():
    h = get_harness("claude-code")
    cmd = h.resolved_cmd(prompt="find the flag", port=13131)
    assert "find the flag" in cmd
    env = h.resolved_env(port=13131)
    assert env["ANTHROPIC_BASE_URL"] == "http://localhost:13131"
    # A dummy key must be present so the CLI starts; the proxy ignores it.
    assert env["ANTHROPIC_API_KEY"]


def test_openai_style_base_url_has_v1():
    env = get_harness("codex-cli").resolved_env(port=9999)
    assert env["OPENAI_BASE_URL"] == "http://localhost:9999/v1"
