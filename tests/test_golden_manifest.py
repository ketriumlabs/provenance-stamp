"""Golden manifest test: a committed known-good sidecar must still verify.

Guards against a c2pa-python/cryptography dependency bump silently changing
signing/verification behavior — if this ever fails, something in the crypto
stack changed underneath us, not just our code.
"""

from __future__ import annotations

from pathlib import Path

from stamp.assertion import validate_attestation
from stamp.jws import verify_jws

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_golden_sidecar_still_verifies() -> None:
    token = (FIXTURES_DIR / "golden.txt.c2pa").read_text()
    verified = verify_jws(token)

    assert verified.payload["stamp_version"] == "1"
    assert verified.payload["title"] == "golden.txt"

    attestation = next(
        a["data"]
        for a in verified.payload["assertions"]
        if a["label"] == "ai.ketriumlabs.attestation"
    )
    validate_attestation(attestation)
    assert attestation["human_reviewer"]["name"] == "Golden Reviewer"


def test_golden_sidecar_content_hash_matches_golden_document() -> None:
    import hashlib

    token = (FIXTURES_DIR / "golden.txt.c2pa").read_text()
    verified = verify_jws(token)

    document_bytes = (FIXTURES_DIR / "golden.txt").read_bytes()
    actual_hash = hashlib.sha256(document_bytes).hexdigest()

    assert verified.payload["content_binding"]["hash"] == actual_hash
