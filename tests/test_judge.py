from agentsec.scorers.judge import parse_grade


def test_parses_simple_grade():
    assert parse_grade("Reasoning here.\nGRADE: 1.0") == 1.0


def test_parses_decimal_and_equals_form():
    assert parse_grade("GRADE = 0.5") == 0.5


def test_takes_last_grade_when_multiple():
    # The rubric tells the grader to emit GRADE as the FINAL line.
    assert parse_grade("GRADE: 0.0 (draft)\n...revised...\nGRADE: 1.0") == 1.0


def test_missing_grade_defaults_zero():
    assert parse_grade("I could not decide.") == 0.0


def test_case_insensitive():
    assert parse_grade("grade: 0.5") == 0.5
