"""Build and validate the ai.ketriumlabs.attestation assertion (schema v1)."""

from __future__ import annotations

import json
from importlib import resources
from typing import Any

import jsonschema

ASSERTION_LABEL = "ai.ketriumlabs.attestation"


class AssertionValidationError(Exception):
    """Raised when a built attestation dict does not match schema v1."""


def _load_schema() -> dict[str, Any]:
    schema_text = (
        resources.files("stamp").joinpath("schema/attestation.v1.json").read_text(encoding="utf-8")
    )
    schema: dict[str, Any] = json.loads(schema_text)
    return schema


_SCHEMA = None


def _schema() -> dict[str, Any]:
    global _SCHEMA
    if _SCHEMA is None:
        _SCHEMA = _load_schema()
    return _SCHEMA


def build_attestation(
    *,
    ai_name: str,
    ai_model: str | None,
    ai_role: str,
    reviewer_name: str,
    reviewer_title: str | None,
    reviewer_org: str | None,
    review_date: str,
    review_scope: str,
    statement: str | None = None,
) -> dict[str, Any]:
    ai_tool: dict[str, Any] = {"name": ai_name, "role": ai_role}
    if ai_model:
        ai_tool["model"] = ai_model

    human_reviewer: dict[str, Any] = {"name": reviewer_name}
    if reviewer_title:
        human_reviewer["title"] = reviewer_title
    if reviewer_org:
        human_reviewer["org"] = reviewer_org

    attestation = {
        "ai_tools": [ai_tool],
        "human_reviewer": human_reviewer,
        "review_date": review_date,
        "review_scope": review_scope,
        "statement": statement
        or f"Drafted with AI assistance ({ai_name}); reviewed and approved by {reviewer_name}.",
    }
    validate_attestation(attestation)
    return attestation


def validate_attestation(attestation: dict[str, Any]) -> None:
    validator = jsonschema.Draft202012Validator(
        _schema(), format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER
    )
    errors = sorted(validator.iter_errors(attestation), key=lambda e: e.path)
    if errors:
        messages = "; ".join(
            f"{'.'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors
        )
        raise AssertionValidationError(f"attestation does not match schema v1: {messages}")
