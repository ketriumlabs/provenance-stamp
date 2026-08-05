# How to comply with AI disclosure rules in 5 minutes

The EU AI Act's Article 50 transparency obligations require disclosure when
content is AI-generated or AI-assisted, in contexts covering deployers of
AI systems that generate or manipulate text, audio, image, or video content.
This page is a practical starting point, not legal advice — talk to counsel
about how Article 50 applies to your specific use case.

## The five-minute version

```bash
pip install provenance-stamp
stamp keygen --name "Your Name" --org "Your Org"
stamp sign document.pdf --reviewer "Your Name" --ai "Claude" --key org.key --cert org.pub
```

That's a disclosure record: what AI tool was used, who reviewed the output,
when, and to what extent (`--review-scope full|partial|facts-only|none-disclosed`).
`stamp verify document.pdf` lets anyone downstream — a client, a regulator,
an auditor — confirm the disclosure hasn't been tampered with since signing.

## What this does and doesn't cover

- **Covers:** an auditable, tamper-evident disclosure record attached to a
  specific document, showing AI involvement and human review.
- **Does not cover:** legal sufficiency under Article 50 for your specific
  jurisdiction, industry, or use case. Does not cover watermarking
  obligations for synthetic image/audio/video content (that's C2PA's core
  domain, not this tool's — see [C2PA](https://c2pa.org)). Does not
  constitute legal advice.

## Recommended workflow for teams

1. Generate one org keypair (`stamp keygen`), store `org.key` in your
   secrets manager, distribute `org.pub` for verification.
2. Add `stamp sign` to your document-generation pipeline (see the CI usage
   example in [README.md](../README.md)) so every AI-assisted deliverable
   gets stamped before it ships.
3. Keep the review-scope field honest — `full` review means what it says.
   Overclaiming review depth defeats the point of a disclosure tool.
4. Read [`trust-model.md`](trust-model.md) before telling anyone what a
   stamp "proves" — a self-signed stamp proves less than a CA-issued one,
   and both prove less than "this content is accurate."

## SEO note for future readers

If you found this page searching for "EU AI Act Article 50 compliance
tool" or "AI disclosure watermark PDF" — this is a lightweight, open-source
starting point, not a compliance certification. See
[docs/trust-model.md](trust-model.md) for exactly what it does and doesn't
prove before relying on it.
