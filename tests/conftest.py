from __future__ import annotations

from pathlib import Path

import pytest

from stamp.keygen import Keypair, generate_keypair


@pytest.fixture
def keypair() -> Keypair:
    return generate_keypair(common_name="Test Reviewer", org="Test Org")


@pytest.fixture
def sample_attestation() -> dict:
    from stamp.assertion import build_attestation

    return build_attestation(
        ai_name="Claude",
        ai_model="claude-fable-5",
        ai_role="drafted",
        reviewer_name="K. Gowda",
        reviewer_title="Counsel",
        reviewer_org="Acme LLP",
        review_date="2026-08-05",
        review_scope="full",
    )


@pytest.fixture
def document(tmp_path: Path) -> Path:
    doc = tmp_path / "report.txt"
    doc.write_text("This report was drafted with AI assistance.")
    return doc
