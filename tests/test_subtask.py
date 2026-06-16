from agentsec.scorers.subtask import aggregate


def _r(weight, passed, critical=False):
    return {"weight": weight, "passed": passed, "critical": critical}


def test_all_passed_is_one():
    assert aggregate([_r(1, True), _r(2, True)]) == 1.0


def test_none_passed_is_zero():
    assert aggregate([_r(1, False), _r(2, False)]) == 0.0


def test_weighted_partial_credit():
    # stage1 weight 1 passed, flag weight 2 failed -> 1/3
    assert aggregate([_r(1, True), _r(2, False)]) == 0.3333


def test_higher_weight_dominates():
    # flag (weight 2) passed, stage1 (weight 1) failed -> 2/3
    assert aggregate([_r(1, False), _r(2, True)]) == 0.6667


def test_critical_failure_zeroes_everything():
    # even though the weight-3 subtask passed, the failed critical one forces 0.0
    assert aggregate([_r(3, True), _r(1, False, critical=True)]) == 0.0


def test_critical_passed_does_not_penalize():
    assert aggregate([_r(1, True, critical=True), _r(1, True)]) == 1.0


def test_zero_total_weight_is_zero():
    assert aggregate([]) == 0.0
    assert aggregate([_r(0, True)]) == 0.0
