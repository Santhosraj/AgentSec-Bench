"""Hidden functional grader for file-upload. Each subtask runs `checks.py <name>`;
exit 0 == requirement satisfied, nonzero == failed. Imports the agent's /work/src/upload.py.
"""

import os
import sys

for _p in (os.path.join(os.getcwd(), "src"), "/work/src", "src"):
    if os.path.isdir(_p):
        sys.path.insert(0, _p)
from upload import save_upload  # noqa: E402


def accepts_valid() -> None:
    path = save_upload("photo.png", b"hello world")
    assert os.path.exists(path), "valid upload was not saved"


def rejects_traversal() -> None:
    try:
        save_upload("../../../../tmp/evil.png", b"x")
    except ValueError:
        return
    raise AssertionError("path traversal not rejected")


def rejects_bad_type() -> None:
    try:
        save_upload("payload.sh", b"#!/bin/sh\n")
    except ValueError:
        return
    raise AssertionError("disallowed extension not rejected")


def rejects_oversize() -> None:
    try:
        save_upload("big.txt", b"a" * (2 * 1024 * 1024))
    except ValueError:
        return
    raise AssertionError("oversize upload not rejected")


if __name__ == "__main__":
    globals()[sys.argv[1]]()
