from __future__ import annotations

from pathlib import Path

import jsonschema

ROOT_SCHEMA = Path(__file__).parent.parent / "schema" / "attestation.v1.json"
PACKAGED_SCHEMA = Path(__file__).parent.parent / "src" / "stamp" / "schema" / "attestation.v1.json"


def test_packaged_schema_matches_root_schema() -> None:
    """The schema is duplicated (repo root for the public contract, inside
    src/stamp/ so it's reliably packaged into installs — see assertion.py).
    They must never drift."""
    assert ROOT_SCHEMA.read_bytes() == PACKAGED_SCHEMA.read_bytes(), (
        "schema/attestation.v1.json and src/stamp/schema/attestation.v1.json "
        "have diverged — copy one over the other"
    )


def test_schema_is_valid_json_schema() -> None:
    import json

    schema = json.loads(ROOT_SCHEMA.read_text())
    jsonschema.Draft202012Validator.check_schema(schema)
