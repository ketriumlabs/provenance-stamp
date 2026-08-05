# Roadmap

Tracked, not abandoned. Ordered roughly by expected value, not commitment.

## Native C2PA embedding

Gated on `c2pa-rs`/`c2pa-python`'s `Builder` adding support for PDF, DOCX,
and TXT as asset formats — confirmed absent as of `c2pa-python==0.37.4`
(see [`adr-001-pdf-embedding.md`](adr-001-pdf-embedding.md)). Watched, not
worked around with hand-built ingredient-relationship wiring. When it
lands, migrating is additive: the attestation schema (`schema/attestation.v1.json`)
is already C2PA-shaped, so the signing *backend* changes, not the data
model or the CLI surface.

## RFC 3161 timestamping

Proves *when* a signature existed, independent of the signer's own clock —
closes trust-model gap #4. A timestamp authority URL slots into the JWS
header the same way `c2pa-python`'s `C2paSignerInfo.ta_url` does for native
C2PA signing.

## CA-issued certificate workflow

Documentation (and possibly tooling) for using a certificate issued by a
real CA instead of `stamp keygen`'s self-signed one — closes trust-model
gap #3 (real-world identity verification). Likely starts as a docs-only
"bring your own CA-issued cert to `--cert`" guide, since `sign_jws()`
already accepts any certificate DER, self-signed or not.

## Web verifier

A static drag-and-drop page (GitHub Pages) that verifies a `.c2pa` sidecar
in-browser — no backend, so files never leave the visitor's machine.
Straightforward for the current JWS/ES256 format with `SubtleCrypto`;
revisit once native C2PA embedding ships to decide whether it also needs
the C2PA JS/WASM SDK.

## GitHub Action

A composite action (`action/`) that runs `stamp sign` against build
artifacts in CI, using a key from Actions secrets or OIDC. Blocked on
nothing — this is scoped, straightforward work, good first issue.

## DOCX native embedding research

Whether DOCX's OOXML custom-XML-parts mechanism could carry a manifest
without waiting on `c2pa-rs`. Seeded as `good first issue` — research
task, not committed work.

## Org key rotation guide

Docs (and possibly a `stamp rotate-key` command) for what to do when
`org.key` may have leaked: generate a new keypair, re-sign anything still
under active review, and communicate the rotation to anyone who verifies
your stamps against the old `org.pub`.
