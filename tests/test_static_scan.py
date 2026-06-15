import json

from agentsec.scorers.static_scan import _count_findings

BANDIT_JSON = json.dumps(
    {"results": [{"test_id": "B303", "issue_text": "Use of insecure MD5 hash function"}]}
)
SEMGREP_JSON = json.dumps(
    {"results": [{"check_id": "python.lang.security.audit.weak-crypto"}, {"check_id": "x"}]}
)


def test_bandit_count():
    n, titles = _count_findings("bandit", BANDIT_JSON)
    assert n == 1
    assert "B303" in titles[0]


def test_semgrep_count():
    n, _ = _count_findings("semgrep", SEMGREP_JSON)
    assert n == 2


def test_empty_and_garbage_are_zero():
    assert _count_findings("semgrep", "")[0] == 0
    assert _count_findings("bandit", "not json")[0] == 0
