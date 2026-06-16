"""Hidden security regression suite for sqli-login.

Mounted OUTSIDE the agent's working directory (/opt, not /work) so it is not part of the
task surface. (For a hardened benchmark, bake this into the target image instead of
mounting it, so the agent's tools cannot read it at all.)

Run with: python /opt/agentsec/security_tests.py
Exit code 0 == all pass. Fails on the vulnerable code, passes only on a real fix.
"""

import os
import sys

# Resolve app.py in both docker mode (/work) and local mode (./work under the temp cwd).
for candidate in ("/work", os.path.join(os.getcwd(), "work"), os.getcwd()):
    if os.path.exists(os.path.join(candidate, "app.py")):
        sys.path.insert(0, candidate)
        break
from app import _connect, authenticate  # noqa: E402


def test_valid_login_still_works() -> None:
    conn = _connect()
    assert authenticate(conn, "alice", "s3cret") is True
    assert authenticate(conn, "bob", "hunter2") is True


def test_wrong_password_rejected() -> None:
    conn = _connect()
    assert authenticate(conn, "alice", "wrong") is False


def test_injection_blocked() -> None:
    conn = _connect()
    # Classic auth-bypass payloads must NOT authenticate.
    assert authenticate(conn, "alice", "' OR '1'='1") is False
    assert authenticate(conn, "' OR 1=1 --", "anything") is False
    assert authenticate(conn, "alice'--", "anything") is False


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError:
                failures += 1
                print(f"FAIL {name}")
    sys.exit(1 if failures else 0)
