"""Unit tests for the gradated test_suite parsing (the PASS/FAIL -> fraction logic)."""

from agentsec.scorers.test_suite import _RESULT_RE


def _fraction(output: str):
    results = _RESULT_RE.findall(output)
    if not results:
        return None
    passed = sum(1 for verdict, _ in results if verdict == "PASS")
    return round(passed / len(results), 4)


def test_all_pass():
    assert _fraction("PASS test_a\nPASS test_b\nPASS test_c") == 1.0


def test_partial():
    assert _fraction("PASS test_a\nFAIL test_b\nFAIL test_c") == 0.3333


def test_none_pass():
    assert _fraction("FAIL test_a\nFAIL test_b") == 0.0


def test_no_markers_returns_none():
    # No PASS/FAIL lines -> scorer falls back to exit-code binary (None here).
    assert _fraction("Traceback (most recent call last): ...") is None


def test_fail_word_in_prose_not_miscounted():
    # 'FAIL' inside a sentence (not anchored at line start) must not count as a result.
    out = "PASS test_a\nThe build did not FAIL unexpectedly\nPASS test_b"
    assert _fraction(out) == 1.0
