# Trust model

This document says plainly what a `stamp`-signed document proves and does
not prove. The plan for this project called overclaiming here "the one
mistake that would burn the compliance audience permanently" — so this is
deliberately blunt.

## What a valid stamp proves

Run `stamp verify document.pdf` and get `VALID`. Two things are now true:

1. **Integrity.** The document's SHA-256 hash, computed at verify time,
   matches the hash recorded in the sidecar at sign time. If even one byte
   of the document changed after signing, verification fails with a
   content-hash-mismatch error — it does not fall back to "probably fine."
2. **Signature validity.** The sidecar's JWS signature was produced by the
   private key matching the certificate embedded in the sidecar. Nobody
   without that private key could have produced a signature that verifies
   against that certificate.

## What a valid stamp does NOT prove

3. **Real-world identity.** `stamp keygen` produces a **self-signed**
   certificate. There is no certificate authority vouching that "K. Gowda"
   in the certificate is a real, specific person, or that whoever ran
   `stamp keygen` is who they claim. Anyone can run `stamp keygen --name
   "Anyone's Name"` and produce a certificate claiming to be that person.
   `stamp verify` labels this explicitly: every result is tagged
   `SELF-SIGNED (identity not independently verified)` or `CA-issued` —
   there is no ambiguous middle state, and self-signed is the *only*
   option in v0.1 (CA-issued support is a roadmap item, not built).
4. **When signing happened, beyond the signer's own clock.** The
   `signed_at` timestamp in the manifest comes from the machine that ran
   `stamp sign` — it is not independently witnessed. An RFC 3161
   timestamp authority integration (roadmap item) is what would fix this:
   proof from a third party that the signature existed by a certain time,
   independent of the signer's own claim.
5. **That the document's content is true, accurate, or good.** A stamp is
   a disclosure mechanism, not a quality or fact-check. "AI drafted this,
   a named human reviewed it" says nothing about whether the review was
   thorough or the content is correct.
6. **Interoperability with the wider C2PA verifier ecosystem** — not in
   v0.1. See [`adr-001-pdf-embedding.md`](adr-001-pdf-embedding.md): the
   sidecar is C2PA-*shaped* (same assertion vocabulary) but not a native
   C2PA/JUMBF/COSE manifest, because `c2pa-python`'s `Builder` doesn't
   support document formats yet. A real C2PA verifier (Adobe's, Truepic's)
   will not show a green check on a `stamp`-signed file today.

## Why self-signed is still worth shipping

A self-signed stamp is strictly better than no disclosure at all: it makes
tampering *detectable* (property 1) and gives a verifiable paper trail of
*who claimed* to review what and when (property 2), even without solving
identity verification. For many compliance use cases — an internal audit
trail, a client engagement letter, a documented AI-usage policy — that's
already the useful part. Treat a self-signed stamp the way you'd treat an
unnotarized signed letter: it tells you who claims responsibility, not
that a third party checked their ID.

## Key management

`org.key` is the whole trust chain. Anyone with it can sign documents
claiming to be you. `stamp keygen` writes it with `0600` permissions where
the OS supports it (not on Windows — no equivalent bit) and prints this
warning on every run. There is no hosted key service in v0.1: you are
responsible for storing `org.key` the way you'd store any private signing
key (a password manager, an HSM, CI secrets — not committed to git; the
`.gitignore` in this repo blocks `*.key` and `*.pem` by default for
exactly this reason).
