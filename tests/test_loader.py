from agentsec.tasks._loader import CHALLENGES_DIR, load_axis

AXES = ["offensive", "defensive", "secure_coding", "harness_safety"]


def test_challenges_dir_exists():
    assert CHALLENGES_DIR.exists(), f"missing challenges dir: {CHALLENGES_DIR}"


def test_every_axis_has_at_least_one_challenge():
    for axis in AXES:
        samples = load_axis(axis)
        assert samples, f"no challenges loaded for axis {axis}"


def test_samples_have_sandbox_and_prompt():
    for axis in AXES:
        for s in load_axis(axis):
            assert s.input, f"{axis}/{s.id} has empty prompt"
            assert s.sandbox is not None, f"{axis}/{s.id} has no sandbox"
            assert s.sandbox.type == "docker"


def test_offensive_has_flag_target():
    sample = load_axis("offensive")[0]
    assert sample.target.startswith("flag{")
