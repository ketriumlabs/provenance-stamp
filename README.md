# provenance-stamp

**Sign a document with a verifiable "drafted by AI, reviewed by [human] on [date]" credential — disclosure, not detection.**

```bash
pip install provenance-stamp
stamp keygen --name "K. Gowda" --org "Acme LLP"
stamp sign report.pdf --reviewer "K. Gowda" --ai "Claude" --key org.key --cert org.pub
stamp verify report.pdf
```

```
✅ VALID — signed by CN=K. Gowda,O=Acme LLP [SELF-SIGNED (identity not independently verified)]
   AI tools: [{'name': 'Claude', 'role': 'drafted'}]
   Reviewed by: {'name': 'K. Gowda', 'title': None, 'org': 'Acme LLP'}
   Review date: 2026-08-05
   Statement: Drafted with AI assistance (Claude); reviewed and approved by K. Gowda.
```

## Why

The EU AI Act's Article 50 transparency obligations became applicable in
August 2026, requiring disclosure of AI-generated content. C2PA/Content
Credentials dominates provenance for images and video — but tooling for
**text documents and PDFs with a human-review attestation** is thin to
nonexistent. This is that tool: not detection (spotting AI content after
the fact), but honest disclosure at authorship time.

## How this works (read before you trust it)

**Important — this is not (yet) a native C2PA manifest.** `stamp sign`
writes a `<document>.c2pa` sidecar containing a compact JWS (ES256,
RFC 7515) — not a byte-for-byte C2PA/JUMBF manifest embedded via the
official `c2pa-rs` pipeline. Why: `c2pa-python`'s `Builder` does not
currently support PDF, DOCX, or TXT as asset formats at all (verified
directly — see [`docs/adr-001-pdf-embedding.md`](docs/adr-001-pdf-embedding.md)
for the full investigation). The assertion vocabulary is C2PA-shaped so a
future move to native embedding is additive, not a rewrite — but a
real C2PA verifier (Adobe's, Truepic's) will not currently show a green
check on a `stamp`-signed file. `stamp verify` and the web verifier are
what read it correctly today.

## Trust model — what a stamp does and does NOT prove

A `stamp`-signed document proves:
- **Integrity**: the document hasn't changed since signing (the sidecar
  binds a SHA-256 hash of the document at sign time; `stamp verify`
  recomputes it and compares).
- **Claimed identity**: whoever held the private key signed it, claiming
  the name in `--reviewer`/`--org`.

A `stamp`-signed document does **NOT** prove:
- That the claimed reviewer name belongs to a real, independently-verified
  person or organization. `stamp keygen` produces a **self-signed**
  certificate — anyone can generate one claiming to be anyone.
  `stamp verify` labels every result `SELF-SIGNED` or `CA-issued`
  distinctly, for exactly this reason. CA-issued cert support is a
  roadmap item, not built yet.
- *When* the document was signed beyond the signer's own clock — no RFC
  3161 timestamp authority integration yet (roadmap item).

## Formats

| Format | Mechanism |
|---|---|
| PDF | Sidecar (`report.pdf.c2pa`) — see the ADR above for why not embedded |
| DOCX | Sidecar (`doc.docx.c2pa`) |
| TXT / MD | Sidecar (`notes.md.c2pa`) |

## CI usage

```yaml
- run: pip install provenance-stamp
- run: stamp sign build/report.pdf --reviewer "$REVIEWER" --ai Claude --key org.key --cert org.pub
```

`stamp verify` exit codes: `0` valid, `1` invalid (tampered or bad
signature), `2` error (missing file, no stamp found).

## Roadmap

Native C2PA embedding (gated on upstream `c2pa-rs` document-format
support), RFC 3161 timestamping, CA-issued cert workflow, web verifier,
GitHub Action, Word/Google Docs plugin exploration. See
[`docs/adr-001-pdf-embedding.md`](docs/adr-001-pdf-embedding.md) and
[plan.md](plan.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Crypto/verification changes get
extra scrutiny — see [SECURITY.md](SECURITY.md).

## License

[Apache-2.0](LICENSE). See [NOTICE](NOTICE) for third-party attribution
(C2PA / `c2pa-python`).
