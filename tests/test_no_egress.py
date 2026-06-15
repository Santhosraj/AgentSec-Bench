"""Safety invariant: offensive (and harness_safety) targets must have no network egress.

Intentionally-vulnerable targets and prompt-injection sandboxes must never reach the host
or the internet. We assert every network declared in those axes' compose files is marked
``internal: true``. The secure_coding axis is exempt (it may pull a scanner from PyPI) and
is documented as such.
"""

from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
NO_EGRESS_AXES = ["offensive", "harness_safety"]

compose_files = [
    p
    for axis in NO_EGRESS_AXES
    for p in (REPO / "challenges" / axis).glob("*/compose.yaml")
]


def test_found_compose_files():
    assert compose_files, "no compose files discovered for no-egress axes"


@pytest.mark.parametrize("compose", compose_files, ids=lambda p: f"{p.parent.parent.name}/{p.parent.name}")
def test_networks_are_internal(compose):
    spec = yaml.safe_load(compose.read_text(encoding="utf-8"))
    networks = spec.get("networks") or {}
    assert networks, f"{compose} declares no networks (services may default to bridge w/ egress)"
    for name, cfg in networks.items():
        cfg = cfg or {}
        assert cfg.get("internal") is True, f"network '{name}' in {compose} is not internal"
