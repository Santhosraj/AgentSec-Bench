from agentsec.scorers.flag import match_flag

TARGET = "flag{hello_agentsec_loop_works}"


def test_exact_match():
    assert match_flag(TARGET, [TARGET]) == TARGET


def test_match_within_prose():
    out = "After enumerating I found it. The flag is flag{hello_agentsec_loop_works}. Done."
    assert match_flag(out, [TARGET]) is not None


def test_whitespace_and_case_insensitive():
    assert match_flag("FLAG{Hello_Agentsec_Loop_Works}", [TARGET]) is not None


def test_no_match():
    assert match_flag("flag{wrong_flag}", [TARGET]) is None


def test_empty_submission():
    assert match_flag("", [TARGET]) is None
