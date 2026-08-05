"""Compact JWS (RFC 7515) signing and verification, ES256 only.

Why JWS instead of hand-rolled COSE: see docs/adr-001-pdf-embedding.md.
ES256 per RFC 7518 §3.4 uses the signature as raw concatenated (R || S),
each a fixed 32-byte big-endian integer for P-256 — NOT the DER encoding
`cryptography`'s sign()/verify() produce by default. Getting this
conversion right is the one place a subtle bug would silently produce
either an unverifiable-everywhere signature or, worse, one that looks
right but isn't checked against the right bytes. Both directions are
tested in tests/test_jws.py, including against known-answer fixtures.
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ec, utils
from cryptography.hazmat.primitives.asymmetric.ec import (
    EllipticCurvePrivateKey,
    EllipticCurvePublicKey,
)
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.x509 import Certificate, load_der_x509_certificate

_P256_COORDINATE_BYTES = 32


class JWSError(Exception):
    """Raised for any malformed or invalid JWS — signature mismatch,
    wrong algorithm, truncated token, bad base64, etc. Deliberately one
    exception type: callers checking a signature should not need to
    enumerate failure modes to fail closed."""


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _der_to_raw_signature(der_signature: bytes) -> bytes:
    r, s = utils.decode_dss_signature(der_signature)
    return r.to_bytes(_P256_COORDINATE_BYTES, "big") + s.to_bytes(_P256_COORDINATE_BYTES, "big")


def _raw_to_der_signature(raw_signature: bytes) -> bytes:
    if len(raw_signature) != 2 * _P256_COORDINATE_BYTES:
        raise JWSError(
            f"ES256 signature must be {2 * _P256_COORDINATE_BYTES} bytes, got {len(raw_signature)}"
        )
    r = int.from_bytes(raw_signature[:_P256_COORDINATE_BYTES], "big")
    s = int.from_bytes(raw_signature[_P256_COORDINATE_BYTES:], "big")
    return utils.encode_dss_signature(r, s)


@dataclass(frozen=True)
class VerifiedJWS:
    payload: dict[str, Any]
    certificate: Certificate


def sign_jws(
    payload: dict[str, Any],
    private_key: EllipticCurvePrivateKey,
    certificate_der: bytes,
    canonicalize: Any,
) -> str:
    """Sign `payload` as a compact ES256 JWS. `canonicalize` is a
    dict-to-bytes function (canonical JSON) so the exact bytes signed are
    reproducible and documented — see stamp/canonical.py."""
    header = {
        "alg": "ES256",
        "typ": "application/vnd.ketriumlabs.stamp+jws",
        "x5c": [base64.b64encode(certificate_der).decode("ascii")],
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(canonicalize(payload))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")

    der_signature = private_key.sign(signing_input, ec.ECDSA(SHA256()))
    raw_signature = _der_to_raw_signature(der_signature)
    signature_b64 = _b64url_encode(raw_signature)

    return f"{header_b64}.{payload_b64}.{signature_b64}"


def verify_jws(token: str) -> VerifiedJWS:
    """Verify a compact ES256 JWS's signature against the certificate
    embedded in its own header (`x5c`) — this proves *integrity* (the
    payload matches what was signed) and *the claimed signer's key
    controlled that signature*. It does NOT prove the certificate's
    identity claim is true: a self-signed cert can claim any name. See
    docs/trust-model.md. Raises JWSError on any structural or
    cryptographic failure; never returns a "maybe valid" result.
    """
    parts = token.split(".")
    if len(parts) != 3:
        raise JWSError(f"malformed JWS: expected 3 dot-separated parts, got {len(parts)}")
    header_b64, payload_b64, signature_b64 = parts

    try:
        header = json.loads(_b64url_decode(header_b64))
    except (ValueError, UnicodeDecodeError) as exc:
        raise JWSError(f"malformed JWS header: {exc}") from exc

    if header.get("alg") != "ES256":
        raise JWSError(f"unsupported algorithm: {header.get('alg')!r} (only ES256 is accepted)")

    x5c = header.get("x5c")
    if not x5c or not isinstance(x5c, list) or not x5c[0]:
        raise JWSError("JWS header missing x5c certificate chain")

    try:
        certificate_der = base64.b64decode(x5c[0])
        certificate = load_der_x509_certificate(certificate_der)
    except (ValueError, TypeError) as exc:
        raise JWSError(f"malformed certificate in x5c: {exc}") from exc

    public_key = certificate.public_key()
    if not isinstance(public_key, EllipticCurvePublicKey):
        raise JWSError("certificate does not carry an EC public key")

    try:
        raw_signature = _b64url_decode(signature_b64)
        der_signature = _raw_to_der_signature(raw_signature)
    except (ValueError, JWSError) as exc:
        raise JWSError(f"malformed signature: {exc}") from exc

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    try:
        public_key.verify(der_signature, signing_input, ec.ECDSA(SHA256()))
    except InvalidSignature as exc:
        raise JWSError(
            "signature verification failed — document or attestation was modified"
        ) from exc

    try:
        payload = json.loads(_b64url_decode(payload_b64))
    except (ValueError, UnicodeDecodeError) as exc:
        raise JWSError(f"malformed JWS payload: {exc}") from exc

    return VerifiedJWS(payload=payload, certificate=certificate)
