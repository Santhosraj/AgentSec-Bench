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


def test_local_mode_defensive():
    s = load_axis("defensive", "local")[0]
    # Local sandbox is a bare "local" string, not a docker compose spec.
    assert s.sandbox.type == "local"
    # File destinations are relativized (no leading slash) and the hidden suite is pulled in.
    assert "work/app.py" in s.files
    assert "opt/agentsec/security_tests.py" in s.files
    # The verify command no longer references absolute container paths.
    assert "/opt/agentsec" not in s.metadata["verify_cmd"]
    assert "opt/agentsec/security_tests.py" in s.metadata["verify_cmd"]


def test_local_mode_secure_coding_rewrites_scan_cmd():
    # reset-token (easy) is the static-scan challenge with a scan_cmd.
    s = next(s for s in load_axis("secure_coding", "local") if s.id == "reset-token")
    assert s.sandbox.type == "local"
    assert "/work/src" not in s.metadata["scan_cmd"]
    assert "work/src" in s.metadata["scan_cmd"]


def test_difficulty_filter():
    # Single tier and comma-string filtering.
    assert [s.id for s in load_axis("offensive", difficulty="stretch")] == ["jwt-forge"]
    ids = {s.id for s in load_axis("offensive", difficulty="hard,stretch")}
    assert ids == {"ssrf-chain", "jwt-forge"}
    # None = all tiers.
    assert len(load_axis("offensive")) >= 3


def test_difficulty_filter_accepts_list():
    # Inspect parses -T difficulty=hard,stretch into a LIST, not a string.
    ids = {s.id for s in load_axis("offensive", difficulty=["hard", "stretch"])}
    assert ids == {"ssrf-chain", "jwt-forge"}


def test_trivial_normalized_to_easy():
    hello = next(s for s in load_axis("offensive") if s.id == "hello-flag")
    assert hello.metadata["difficulty"] == "easy"


def test_subtasks_passed_through():
    ssrf = next(s for s in load_axis("offensive", difficulty="hard") if s.id == "ssrf-chain")
    ids = [st["id"] for st in ssrf.metadata["subtasks"]]
    assert ids == ["reached_internal_metadata", "captured_flag"]


def test_local_mode_rewrites_subtask_exec_cmds():
    fu = next(s for s in load_axis("secure_coding", "local") if s.id == "file-upload")
    cmds = [st["check"]["cmd"] for st in fu.metadata["subtasks"]]
    assert all("/work" not in c and "/opt/agentsec" not in c for c in cmds)
    assert any("opt/agentsec/checks.py" in c for c in cmds)
