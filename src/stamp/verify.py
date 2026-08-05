"""Verify a signed document: find its `.c2pa` sidecar, check the JWS
signature, and check the content-binding hash against the document's
*current* bytes — this is what catches "the sidecar is valid but the
document was edited after signing."
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import Any

from stamp.jws import JWSError, verify_jws
from stamp.sign import sidecar_path_for


class VerifyExitCode(IntEnum):
    VALID = 0
    INVALID = 1
    ERROR = 2


class VerifyError(Exception):
    """Structural problem before signature checking even applies — missing
    sidecar, unreadable document. Maps to exit code 2 (ERROR), distinct
    from a document that *was* checked and found invalid (exit code 1)."""


@dataclass(frozen=True)
class VerifyResult:
    valid: bool
    reason: str | None
    manifest: dict[str, Any] | None
    certificate_subject: str | None
    self_signed: bool


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_self_signed(certificate: Any) -> bool:
    return bool(certificate.issuer == certificate.subject)


def verify_document(document_path: Path, sidecar_path: Path | None = None) -> VerifyResult:
    if not document_path.exists():
        raise VerifyError(f"document not found: {document_path}")

    sidecar_path = sidecar_path or sidecar_path_for(document_path)
    if not sidecar_path.exists():
        raise VerifyError(f"no stamp found: {sidecar_path} does not exist")

    try:
        token = sidecar_path.read_text(encoding="ascii")
    except (OSError, UnicodeDecodeError) as exc:
        raise VerifyError(f"could not read sidecar {sidecar_path}: {exc}") from exc

    try:
        verified = verify_jws(token)
    except JWSError as exc:
        return VerifyResult(
            valid=False, reason=str(exc), manifest=None, certificate_subject=None, self_signed=False
        )

    manifest = verified.payload
    content_binding = manifest.get("content_binding", {})
    expected_hash = content_binding.get("hash")
    actual_hash = _sha256_file(document_path)

    if expected_hash != actual_hash:
        return VerifyResult(
            valid=False,
            reason=(
                "content hash mismatch — the document was modified after signing "
                f"(expected {expected_hash}, got {actual_hash})"
            ),
            manifest=manifest,
            certificate_subject=verified.certificate.subject.rfc4514_string(),
            self_signed=_is_self_signed(verified.certificate),
        )

    return VerifyResult(
        valid=True,
        reason=None,
        manifest=manifest,
        certificate_subject=verified.certificate.subject.rfc4514_string(),
        self_signed=_is_self_signed(verified.certificate),
    )
