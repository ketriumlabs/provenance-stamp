from __future__ import annotations

import pytest

from stamp.assertion import AssertionValidationError, build_attestation, validate_attestation


def test_build_attestation_valid() -> None:
    attestation = build_attestation(
        ai_name="Claude",
        ai_model="claude-fable-5",
        ai_role="drafted",
        reviewer_name="K. Gowda",
        reviewer_title="Counsel",
        reviewer_org="Acme LLP",
        review_date="2026-08-05",
        review_scope="full",
    )
    assert attestation["ai_tools"] == [
        {"name": "Claude", "model": "claude-fable-5", "role": "drafted"}
    ]
    assert attestation["human_reviewer"]["name"] == "K. Gowda"
    assert "Claude" in attestation["statement"]


def test_build_attestation_default_statement() -> None:
    attestation = build_attestation(
        ai_name="Claude",
        ai_model=None,
        ai_role="drafted",
        reviewer_name="K. Gowda",
        reviewer_title=None,
        reviewer_org=None,
        review_date="2026-08-05",
        review_scope="full",
    )
    assert "K. Gowda" in attestation["statement"]
    assert "model" not in attestation["ai_tools"][0]


def test_validate_attestation_rejects_missing_field() -> None:
    with pytest.raises(AssertionValidationError):
        validate_attestation({"ai_tools": []})


def test_validate_attestation_rejects_bad_review_scope() -> None:
    with pytest.raises(AssertionValidationError):
        validate_attestation(
            {
                "ai_tools": [{"name": "Claude", "role": "drafted"}],
                "human_reviewer": {"name": "K. Gowda"},
                "review_date": "2026-08-05",
                "review_scope": "not-a-real-scope",
                "statement": "x",
            }
        )


def test_validate_attestation_rejects_additional_properties() -> None:
    with pytest.raises(AssertionValidationError):
        validate_attestation(
            {
                "ai_tools": [{"name": "Claude", "role": "drafted"}],
                "human_reviewer": {"name": "K. Gowda"},
                "review_date": "2026-08-05",
                "review_scope": "full",
                "statement": "x",
                "unexpected_field": True,
            }
        )


def test_validate_attestation_rejects_bad_date_format() -> None:
    with pytest.raises(AssertionValidationError):
        validate_attestation(
            {
                "ai_tools": [{"name": "Claude", "role": "drafted"}],
                "human_reviewer": {"name": "K. Gowda"},
                "review_date": "not-a-date",
                "review_scope": "full",
                "statement": "x",
            }
        )
