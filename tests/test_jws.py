from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from stamp.canonical import canonical_json
from stamp.jws import JWSError, _der_to_raw_signature, _raw_to_der_signature, sign_jws, verify_jws
from stamp.keygen import generate_keypair


def test_sign_and_verify_round_trip() -> None:
    from cryptography.hazmat.primitives.serialization import load_pem_private_key

    keypair = generate_keypair("Test")
    private_key = load_pem_private_key(keypair.private_key_pem, password=None)

    payload = {"hello": "world", "n": 42}
    token = sign_jws(payload, private_key, keypair.certificate_der, canonicalize=canonical_json)
    verified = verify_jws(token)

    assert verified.payload == payload


def test_verify_rejects_tampered_payload() -> None:
    from cryptography.hazmat.primitives.serialization import load_pem_private_key

    keypair = generate_keypair("Test")
    private_key = load_pem_private_key(keypair.private_key_pem, password=None)

    token = sign_jws({"a": 1}, private_key, keypair.certificate_der, canonicalize=canonical_json)
    header, payload, sig = token.split(".")

    import base64

    tampered_payload_bytes = canonical_json({"a": 999})
    tampered_payload_b64 = base64.urlsafe_b64encode(tampered_payload_bytes).rstrip(b"=").decode()
    tampered_token = f"{header}.{tampered_payload_b64}.{sig}"

    with pytest.raises(JWSError, match="signature verification failed"):
        verify_jws(tampered_token)


def test_verify_rejects_tampered_signature() -> None:
    from cryptography.hazmat.primitives.serialization import load_pem_private_key

    keypair = generate_keypair("Test")
    private_key = load_pem_private_key(keypair.private_key_pem, password=None)
    token = sign_jws({"a": 1}, private_key, keypair.certificate_der, canonicalize=canonical_json)

    header, payload, sig = token.split(".")
    flipped_char = "A" if sig[0] != "A" else "B"
    tampered_token = f"{header}.{payload}.{flipped_char}{sig[1:]}"

    with pytest.raises(JWSError):
        verify_jws(tampered_token)


def test_verify_rejects_malformed_token() -> None:
    with pytest.raises(JWSError, match="malformed JWS"):
        verify_jws("not.a.valid.jws.token")

    with pytest.raises(JWSError, match="malformed JWS"):
        verify_jws("only-one-part")


def test_verify_rejects_wrong_algorithm() -> None:
    import base64
    import json

    header = {"alg": "HS256", "typ": "x", "x5c": ["AA=="]}
    header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).rstrip(b"=").decode()
    payload_b64 = base64.urlsafe_b64encode(b"{}").rstrip(b"=").decode()
    token = f"{header_b64}.{payload_b64}.fakesig"

    with pytest.raises(JWSError, match="unsupported algorithm"):
        verify_jws(token)


def test_der_raw_signature_round_trip() -> None:
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    from cryptography.hazmat.primitives.hashes import SHA256

    private_key = ec.generate_private_key(ec.SECP256R1())
    der_sig = private_key.sign(b"test message", ec.ECDSA(SHA256()))

    raw = _der_to_raw_signature(der_sig)
    assert len(raw) == 64

    der_again = _raw_to_der_signature(raw)
    r1, s1 = utils.decode_dss_signature(der_sig)
    r2, s2 = utils.decode_dss_signature(der_again)
    assert (r1, s1) == (r2, s2)


@given(st.binary(min_size=1, max_size=200))
@settings(max_examples=30)
def test_signature_conversion_round_trips_for_any_message(message: bytes) -> None:
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.hashes import SHA256

    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()

    der_sig = private_key.sign(message, ec.ECDSA(SHA256()))
    raw = _der_to_raw_signature(der_sig)
    der_again = _raw_to_der_signature(raw)

    # The re-derived DER signature must still verify against the original message.
    public_key.verify(der_again, message, ec.ECDSA(SHA256()))


def test_raw_to_der_rejects_wrong_length() -> None:
    with pytest.raises(JWSError, match="must be 64 bytes"):
        _raw_to_der_signature(b"too short")
