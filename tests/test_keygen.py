from __future__ import annotations

from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec

from stamp.keygen import generate_keypair, load_certificate_der, load_private_key, write_keypair


def test_generate_keypair_is_es256() -> None:
    keypair = generate_keypair("Test Reviewer")
    cert = x509.load_pem_x509_certificate(keypair.certificate_pem)
    assert isinstance(cert.public_key(), ec.EllipticCurvePublicKey)
    assert cert.public_key().curve.name == "secp256r1"


def test_generate_keypair_is_self_signed() -> None:
    keypair = generate_keypair("Test Reviewer")
    cert = x509.load_pem_x509_certificate(keypair.certificate_pem)
    assert cert.issuer == cert.subject


def test_generate_keypair_includes_org() -> None:
    keypair = generate_keypair("Test Reviewer", org="Acme LLP")
    cert = x509.load_pem_x509_certificate(keypair.certificate_pem)
    org_attrs = cert.subject.get_attributes_for_oid(x509.oid.NameOID.ORGANIZATION_NAME)
    assert org_attrs[0].value == "Acme LLP"


def test_write_and_load_keypair_round_trip(tmp_path: Path) -> None:
    keypair = generate_keypair("Test Reviewer")
    key_path, cert_path = write_keypair(keypair, tmp_path)

    assert key_path.exists()
    assert cert_path.exists()

    private_key = load_private_key(key_path)
    cert_der = load_certificate_der(cert_path)

    assert isinstance(private_key, ec.EllipticCurvePrivateKey)
    assert cert_der == keypair.certificate_der


def test_load_private_key_rejects_non_ec_key(tmp_path: Path) -> None:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    rsa_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    key_path = tmp_path / "rsa.key"
    key_path.write_bytes(
        rsa_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    import pytest

    with pytest.raises(ValueError, match="does not contain an EC private key"):
        load_private_key(key_path)
