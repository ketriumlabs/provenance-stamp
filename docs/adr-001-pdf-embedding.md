# ADR-001: PDF/document signing does not use c2pa-python's Builder in v0.1

**Status:** Accepted. **Date:** 2026-08-05.

## Context

The plan's flagship path was PDF with an embedded C2PA manifest, via
`c2pa-python` (bindings to `c2pa-rs`), with DOCX/TXT/MD as C2PA sidecar
files as a documented fallback. The plan mandated a day-1 spike to validate
this before building anything else, with an explicit escape valve: *"If PDF
embedding is shaky in the bindings, the fallback is sidecar-first for all
formats... decide by end of day 1, don't fight it for a week."*

## What the spike found

`c2pa-python==0.37.4` (c2pa-rs 0.90.4) was installed and exercised directly:

1. **`Builder.get_supported_mime_types()`** returns only image/audio/video
   formats (png, jpeg, tiff, mp4, wav, etc.) plus `application/c2pa` and a
   few manifest-store types. **`application/pdf` is absent.**
2. **`Reader.get_supported_mime_types()`** *does* include `application/pdf`
   — the SDK can read C2PA data out of a PDF that already has it (e.g. one
   stamped by Adobe tooling), but cannot write one.
3. Attempting `Builder.sign_file()` on a (structurally valid, xref-table-
   correct) PDF fails with `NotSupported: type is unsupported` — both with
   default embedding and with `set_no_embed()` (sidecar/detached mode). The
   MIME-type check happens before the embed/no-embed branch, so no-embed
   does not route around it.
4. Forcing the declared format to `application/c2pa` (the standalone
   manifest-file format, which *is* Builder-supported) gets past the MIME
   check but then fails with `Other: no data to hash` — this format expects
   the source asset to be wired in as a C2PA *ingredient* with its own
   relationship assertion, not handed to `Builder.sign()` as the primary
   asset. Building that correctly is a materially larger scope than a
   sidecar signer — it's the ingredient/relationship model C2PA uses for
   asset-to-asset provenance chains, not a one-file "sign this document"
   flow.

**Conclusion: none of PDF, DOCX, or TXT can be signed through
`c2pa-python`'s `Builder` in this SDK version — not embedded, not sidecar —
without ingredient-model engineering well outside a one-week v0.1.**

## Decision

v0.1 does **not** route document signing through `c2pa-python`'s `Builder`
at all. Instead:

- The attestation is a JSON payload shaped like a C2PA assertion (see
  `schema/attestation.v1.json`), wrapped in a **compact JWS (RFC 7515,
  ES256)** — built with the `cryptography` library directly, not COSE.
- The signed sidecar is written as `<document>.c2pa` (matching the plan's
  file-naming convention), containing the JWS compact string as UTF-8 text.
- `c2pa-python` stays a dependency, used only for its `Reader` — so a
  `.c2pa`-adjacent PDF that *also happens to carry a real embedded C2PA
  manifest* (stamped by other tooling) can still be inspected. `stamp
  verify` does not depend on this path for its own sidecars.

### Why JWS instead of hand-rolling COSE

COSE_Sign1 is easy to get subtly wrong by hand (canonical CBOR encoding,
`Sig_structure` construction, algorithm parameter registration) and getting
a signature format wrong in a *trust* tool is the one place this project
cannot afford a subtle bug. JWS compact serialization
(`base64url(header).base64url(payload).base64url(signature)`) is simpler,
widely implemented, and independently verifiable with any standard JWT/JOSE
library — a real advantage for a verifier ecosystem, even though it isn't
literally "the" C2PA wire format.

### What this means for the "C2PA" framing

**Honesty requirement, non-negotiable per the plan:** this v0.1 sidecar is
**C2PA-*shaped*, not C2PA-*interoperable*.** A real C2PA verifier (Adobe's,
Truepic's, etc.) will not read `<doc>.c2pa` and show a green check — it
expects JUMBF/COSE-encoded manifests embedded via `c2pa-rs`. This is stated
plainly in `README.md`'s trust-model section and `docs/trust-model.md`.
Where it *does* stay aligned with C2PA: the assertion vocabulary (`labels`,
`assertions` array, `claim_generator`), so migrating to a real
`c2pa-rs`-backed pipeline later is a rewrite of the signing backend, not the
data model.

## Consequences

- Interoperability with the wider C2PA verifier ecosystem — one of the
  plan's stated differentiators — does not ship in v0.1. This is now a
  tracked roadmap item (`docs/roadmap.md`), gated on `c2pa-rs` adding
  Builder support for document formats, which is watched, not worked around
  with more hand-rolled ingredient wiring.
- `c2pa-python` remains a real dependency (for `Reader`), so the moment
  Builder support for PDF lands upstream, migrating is additive rather than
  requiring a new dependency.
- The web verifier (`web/`) verifies the JWS format directly (an ES256 JWS
  is straightforward in-browser with `SubtleCrypto` or a small JS JOSE
  library) rather than depending on the C2PA JS/WASM SDK for v0.1's sidecar
  format. The plan's C2PA-WASM-verifier is revisited once native manifests
  ship.

## What was NOT tried

RFC 3161 timestamping, CA-issued certs, and re-attempting the
`application/c2pa` ingredient-relationship path were explicitly out of
scope for the day-1 timebox and remain roadmap items, not abandoned ideas.
