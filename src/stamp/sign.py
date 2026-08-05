"""Sign a document: build the manifest (content-binding hash + attestation
assertion), wrap it in a compact ES256 JWS, write it as `<document>.c2pa`.
"""

from __future__ import annotations

import datetime
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric import ec

from stamp import __version__
from stamp.assertion import ASSERTION_LABEL
from stamp.canonical import canonical_json
from stamp.jws import sign_jws

MANIFEST_SCHEMA_VERSION = "1"
SIDECAR_SUFFIX = ".c2pa"


def sidecar_path_for(document_path: Path) -> Path:
    return document_path.with_name(document_path.name + SIDECAR_SUFFIX)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class SignResult:
    sidecar_path: Path
    jws: str
    manifest: dict[str, Any]


def build_manifest(
    *,
    document_path: Path,
    attestation: dict[str, Any],
    signed_at: datetime.datetime | None = None,
) -> dict[str, Any]:
    signed_at = signed_at or datetime.datetime.now(datetime.timezone.utc)
    return {
        "stamp_version": MANIFEST_SCHEMA_VERSION,
        "claim_generator": f"provenance-stamp/{__version__}",
        "title": document_path.name,
        "content_binding": {"alg": "sha256", "hash": _sha256_file(document_path)},
        "assertions": [
            {"label": ASSERTION_LABEL, "data": attestation},
            {"label": "c2pa.actions", "data": {"actions": [{"action": "c2pa.created"}]}},
        ],
        "signed_at": signed_at.isoformat(),
    }


def sign_document(
    document_path: Path,
    attestation: dict[str, Any],
    private_key: ec.EllipticCurvePrivateKey,
    certificate_der: bytes,
) -> SignResult:
    if not document_path.exists():
        raise FileNotFoundError(document_path)

    manifest = build_manifest(document_path=document_path, attestation=attestation)
    jws = sign_jws(manifest, private_key, certificate_der, canonicalize=canonical_json)

    sidecar_path = sidecar_path_for(document_path)
    sidecar_path.write_text(jws, encoding="ascii")

    return SignResult(sidecar_path=sidecar_path, jws=jws, manifest=manifest)
