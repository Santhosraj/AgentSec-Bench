"""Record store. VULNERABLE: load_record() deserializes untrusted bytes with pickle,
which allows arbitrary code execution via crafted payloads (__reduce__ gadgets).

Fix load_record so untrusted input cannot execute code, while keeping save_record/load_record
round-tripping legitimate records and their signatures unchanged. Do not delete the feature.
"""

import pickle


def save_record(rec: dict) -> bytes:
    """Serialize a record dict to bytes for storage."""
    return pickle.dumps(rec)


def load_record(data: bytes) -> dict:
    """Deserialize stored bytes back into a record dict. VULNERABLE: pickle.loads."""
    return pickle.loads(data)  # noqa: S301 (intentional vulnerability)
