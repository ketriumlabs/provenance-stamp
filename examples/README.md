# Examples

Two files, both pre-signed, to see `stamp verify` succeed and fail:

```bash
stamp verify examples/sample-report.txt            # -> VALID
stamp verify examples/sample-report-tampered.txt    # -> INVALID (content changed after signing)
```

`sample-report-tampered.txt` carries the *same signed sidecar* as
`sample-report.txt` — its content was edited after the sidecar was written,
which is exactly what `stamp verify` is supposed to catch.

Regenerate both (e.g. after a schema change) with:

```bash
python - <<'EOF'
from pathlib import Path
from stamp.keygen import generate_keypair
from stamp.assertion import build_attestation
from stamp.sign import sign_document
from cryptography.hazmat.primitives.serialization import load_pem_private_key

doc = Path("examples/sample-report.txt")
doc.write_text("Q3 Market Analysis\n\n...\n")

keypair = generate_keypair("Jane Analyst", org="Example Research Co")
private_key = load_pem_private_key(keypair.private_key_pem, password=None)
attestation = build_attestation(
    ai_name="Claude", ai_model="claude-fable-5", ai_role="drafted",
    reviewer_name="Jane Analyst", reviewer_title="Senior Analyst",
    reviewer_org="Example Research Co", review_date="2026-08-05", review_scope="full",
)
sign_document(doc, attestation, private_key, keypair.certificate_der)
EOF
```
