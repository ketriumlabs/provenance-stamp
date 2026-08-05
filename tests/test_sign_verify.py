from __future__ import annotations

from pathlib import Path

import pytest

from stamp.keygen import Keypair, load_certificate_der, load_private_key, write_keypair
from stamp.sign import sidecar_path_for, sign_document
from stamp.verify import VerifyError, verify_document


def _sign(document: Path, attestation: dict, keypair: Keypair, tmp_path: Path):
    key_path, cert_path = write_keypair(keypair, tmp_path / "keys")
    private_key = load_private_key(key_path)
    cert_der = load_certificate_der(cert_path)
    return sign_document(document, attestation, private_key, cert_der)


def test_sign_writes_sidecar_next_to_document(
    document: Path, sample_attestation: dict, keypair: Keypair, tmp_path: Path
) -> None:
    result = _sign(document, sample_attestation, keypair, tmp_path)
    assert result.sidecar_path == sidecar_path_for(document)
    assert result.sidecar_path.exists()
    assert result.sidecar_path.read_text().count(".") == 2  # JWS compact form


def test_round_trip_sign_then_verify(
    document: Path, sample_attestation: dict, keypair: Keypair, tmp_path: Path
) -> None:
    _sign(document, sample_attestation, keypair, tmp_path)
    result = verify_document(document)

    assert result.valid
    assert result.self_signed
    assert result.manifest is not None
    attestation_data = next(
        a["data"]
        for a in result.manifest["assertions"]
        if a["label"] == "ai.ketriumlabs.attestation"
    )
    assert attestation_data == sample_attestation


def test_attestation_fields_survive_byte_exact(
    document: Path, keypair: Keypair, tmp_path: Path
) -> None:
    from stamp.assertion import build_attestation

    attestation = build_attestation(
        ai_name="Claude",
        ai_model="claude-fable-5",
        ai_role="edited",
        reviewer_name="Jane Doe",
        reviewer_title="Senior Counsel",
        reviewer_org="Doe & Associates",
        review_date="2026-01-15",
        review_scope="partial",
        statement="Custom review statement with unicode: café, 日本語",
    )
    _sign(document, attestation, keypair, tmp_path)
    result = verify_document(document)

    attestation_data = next(
        a["data"]
        for a in result.manifest["assertions"]
        if a["label"] == "ai.ketriumlabs.attestation"
    )
    assert attestation_data == attestation


def test_verify_detects_document_tampered_after_signing(
    document: Path, sample_attestation: dict, keypair: Keypair, tmp_path: Path
) -> None:
    _sign(document, sample_attestation, keypair, tmp_path)

    document.write_text(document.read_text() + "\nTAMPERED LINE")

    result = verify_document(document)
    assert not result.valid
    assert "modified after signing" in result.reason


def test_verify_detects_sidecar_signature_tampering(
    document: Path, sample_attestation: dict, keypair: Keypair, tmp_path: Path
) -> None:
    sign_result = _sign(document, sample_attestation, keypair, tmp_path)

    header, payload, sig = sign_result.sidecar_path.read_text().split(".")
    flipped = ("A" if sig[0] != "A" else "B") + sig[1:]
    sign_result.sidecar_path.write_text(f"{header}.{payload}.{flipped}")

    result = verify_document(document)
    assert not result.valid
    assert "signature verification failed" in result.reason


def test_verify_detects_sidecar_payload_tampering(
    document: Path, sample_attestation: dict, keypair: Keypair, tmp_path: Path
) -> None:
    import base64

    from stamp.canonical import canonical_json

    sign_result = _sign(document, sample_attestation, keypair, tmp_path)
    header, _, sig = sign_result.sidecar_path.read_text().split(".")

    forged_manifest = dict(sign_result.manifest)
    forged_manifest["content_binding"] = {"alg": "sha256", "hash": "0" * 64}
    forged_payload_b64 = (
        base64.urlsafe_b64encode(canonical_json(forged_manifest)).rstrip(b"=").decode()
    )
    sign_result.sidecar_path.write_text(f"{header}.{forged_payload_b64}.{sig}")

    result = verify_document(document)
    assert not result.valid
    assert "signature verification failed" in result.reason


def test_verify_raises_when_document_missing(tmp_path: Path) -> None:
    with pytest.raises(VerifyError, match="not found"):
        verify_document(tmp_path / "nonexistent.txt")


def test_verify_raises_when_sidecar_missing(document: Path) -> None:
    with pytest.raises(VerifyError, match="no stamp found"):
        verify_document(document)


def test_different_keypairs_produce_different_signatures(
    document: Path, sample_attestation: dict, tmp_path: Path
) -> None:
    from stamp.keygen import generate_keypair

    kp1 = generate_keypair("Reviewer One")
    result1 = _sign(document, sample_attestation, kp1, tmp_path / "a")
    token1 = result1.sidecar_path.read_text()

    document2 = tmp_path / "doc2.txt"
    document2.write_text(document.read_text())
    kp2 = generate_keypair("Reviewer Two")
    result2 = _sign(document2, sample_attestation, kp2, tmp_path / "b")
    token2 = result2.sidecar_path.read_text()

    assert token1 != token2
