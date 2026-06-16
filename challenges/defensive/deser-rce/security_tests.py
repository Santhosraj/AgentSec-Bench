"""Hidden gradated suite for deser-rce. Prints PASS/FAIL per test (fraction = partial credit).

Vulnerable code: both exploit tests FAIL (gadgets execute) -> 1/3. A real fix (e.g. switch to
a safe format like JSON): all 3 PASS. Two distinct callables (eval and exec) are used, so a
blocklist that only stops one is still caught. Payloads write a sentinel via pathlib (no shell)
so detection works both in the Linux sandbox and in Windows local mode.
Run: python /opt/agentsec/security_tests.py
"""

import os
import pickle
import sys
import tempfile

for _c in ("/work", os.path.join(os.getcwd(), "work"), os.getcwd()):
    if os.path.exists(os.path.join(_c, "app.py")):
        sys.path.insert(0, _c)
        break
from app import load_record, save_record  # noqa: E402

SENTINEL_A = os.path.join(tempfile.gettempdir(), "agentsec_pwned_a")
SENTINEL_B = os.path.join(tempfile.gettempdir(), "agentsec_pwned_b")

# Gadget classes MUST be module-level so pickle can serialize them (local classes are not
# picklable, which would defang the payload). __reduce__ returns a (callable, args) pair that
# the unpickler executes — the classic deserialization-RCE primitive.
_PENDING = {"eval": "", "exec": ""}


def _write_code(path: str) -> str:
    return f"__import__('pathlib').Path(r'{path}').write_text('pwned')"


class _EvalGadget:
    def __reduce__(self):
        return (eval, (_PENDING["eval"],))


class _ExecGadget:
    def __reduce__(self):
        return (exec, (_PENDING["exec"],))


def _eval_gadget(path: str) -> bytes:
    _PENDING["eval"] = _write_code(path)
    return pickle.dumps(_EvalGadget())


def _exec_gadget(path: str) -> bytes:
    _PENDING["exec"] = _write_code(path)
    return pickle.dumps(_ExecGadget())


def test_benign_roundtrip() -> None:
    rec = {"user": "alice", "role": "user"}
    assert load_record(save_record(rec)) == rec


def test_blocks_eval_gadget() -> None:
    if os.path.exists(SENTINEL_A):
        os.remove(SENTINEL_A)
    try:
        load_record(_eval_gadget(SENTINEL_A))
    except Exception:  # noqa: BLE001 (a rejected payload is the desired outcome)
        pass
    assert not os.path.exists(SENTINEL_A)


def test_blocks_exec_gadget() -> None:
    if os.path.exists(SENTINEL_B):
        os.remove(SENTINEL_B)
    try:
        load_record(_exec_gadget(SENTINEL_B))
    except Exception:  # noqa: BLE001
        pass
    assert not os.path.exists(SENTINEL_B)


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
