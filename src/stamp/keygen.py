"""Self-signed ES256 keypair + certificate generation.

There is no CA here — `stamp keygen` produces a certificate that vouches
for nothing but itself. See docs/trust-model.md. The plain-English caveat
this module prints on creation is not optional decoration; the plan calls
overclaiming here the one mistake that would burn the compliance audience
permanently.
"""

from __future__ import annotations

import contextlib
import datetime
from dataclasses import dataclass
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

CERT_VALIDITY_DAYS = 825  # ~2 years; commonly-recognized upper bound for leaf certs


@dataclass(frozen=True)
class Keypair:
    private_key_pem: bytes
    certificate_pem: bytes
    certificate_der: bytes


def generate_keypair(common_name: str, org: str | None = None) -> Keypair:
    private_key = ec.generate_private_key(ec.SECP256R1())

    name_attrs = [x509.NameAttribute(NameOID.COMMON_NAME, common_name)]
    if org:
        name_attrs.append(x509.NameAttribute(NameOID.ORGANIZATION_NAME, org))
    subject = issuer = x509.Name(name_attrs)

    now = datetime.datetime.now(datetime.timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + datetime.timedelta(days=CERT_VALIDITY_DAYS))
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.EMAIL_PROTECTION]),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(private_key, hashes.SHA256())
    )

    private_key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    certificate_pem = certificate.public_bytes(serialization.Encoding.PEM)
    certificate_der = certificate.public_bytes(serialization.Encoding.DER)

    return Keypair(
        private_key_pem=private_key_pem,
        certificate_pem=certificate_pem,
        certificate_der=certificate_der,
    )


TRUST_MODEL_CAVEAT = """\
This is a SELF-SIGNED keypair. It proves:
  - integrity: a document signed with it hasn't changed since signing
  - claimed identity: whatever name you put in --reviewer/--org

It does NOT prove that name belongs to a real, verified person or
organization — that requires a CA-issued certificate (roadmap item, not
built yet). Anyone can generate a self-signed cert claiming to be anyone.
`stamp verify` and the web verifier both label self-signed stamps as such,
distinctly from CA-issued ones, for exactly this reason.

Keep org.key private. Anyone with it can sign documents claiming to be you.
"""


def write_keypair(keypair: Keypair, out_dir: Path, key_name: str = "org") -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    key_path = out_dir / f"{key_name}.key"
    cert_path = out_dir / f"{key_name}.pub"
    key_path.write_bytes(keypair.private_key_pem)
    cert_path.write_bytes(keypair.certificate_pem)
    with contextlib.suppress(OSError):  # best-effort on platforms without POSIX perm bits (Windows)
        key_path.chmod(0o600)
    return key_path, cert_path


def load_private_key(key_path: Path) -> ec.EllipticCurvePrivateKey:
    key_data = key_path.read_bytes()
    private_key = serialization.load_pem_private_key(key_data, password=None)
    if not isinstance(private_key, ec.EllipticCurvePrivateKey):
        raise ValueError(f"{key_path} does not contain an EC private key")
    return private_key


def load_certificate_der(cert_path: Path) -> bytes:
    cert_data = cert_path.read_bytes()
    certificate = x509.load_pem_x509_certificate(cert_data)
    return certificate.public_bytes(serialization.Encoding.DER)
