# AI Provenance Stamp — plan.md

**Verdict:** ✅ Build — ride the EU AI Act wave. Risk: Med. Effort-to-payoff: Great timing.

**One-liner:** Sign a document with a verifiable "drafted by AI, reviewed by [human] on [date]" credential — disclosure, not detection.

## Pressure test

- **Prior art:** C2PA/Content Credentials dominates provenance for **images and video**, with 2026 watermarking mandates accelerating it. Multiple 2026 pieces flag a "compliance deadline engineers are missing" — the EU AI Act's transparency obligations (Article 50) became applicable **August 2026**, requiring disclosure of AI-generated content.
- **The gap:** C2PA tooling for **text documents and PDFs with a human-review attestation** is thin to nonexistent. The ecosystem is camera-and-media-first. "Drafted-by-AI + reviewed-by-human-X" as a signable workflow artifact for legal/HR/healthcare docs is not served by any lightweight open tool found.
- **Risks:**
  1. Don't invent a new signature format — you'd lose; **build on C2PA manifests** (c2pa-rs / c2pa-python bindings exist) so stamps are readable by the growing C2PA verifier ecosystem.
  2. Key management scares normal users — mitigate with a "generate my org keypair" one-command flow and honest docs about what a self-signed attestation does and doesn't prove.
  3. Adoption needs a verifier people can use — ship a web-based drag-and-drop verify page; that's half the product.

## Product scope

### MVP (v0.1.0)

- CLI: `stamp keygen`, `stamp sign doc.pdf --reviewer "K. Gowda" --ai "Claude" --key org.key`, `stamp verify doc.pdf`.
- **PDF with embedded C2PA manifest** as the flagship path; DOCX and plain text via **sidecar `.c2pa` files** (C2PA's standard sidecar mechanism — DOCX has no native embedding story yet; be honest about this in docs).
- Custom C2PA assertion carrying the attestation (schema below), alongside standard C2PA actions/claims so generic verifiers still show a valid chain.
- Web verifier: static drag-and-drop page on GitHub Pages rendering the credential chain (green ticks, reviewer, date, AI tool).
- GitHub Action (`ketriumlabs/stamp-action`) that stamps generated docs in CI.

### Non-goals (v0.1)

Hosted key service, RFC 3161 timestamping-authority integration (explicit roadmap item — say so in README), Word/Google Docs plugins, detection of AI content (this is disclosure, the opposite), CA-issued identity verification.

## Attestation design

Custom assertion under a namespaced label, embedded in a standard C2PA manifest so any C2PA verifier sees a well-formed claim even if it can't render our assertion:

```jsonc
// assertion label: "ai.ketriumlabs.attestation" (v1)
{
  "ai_tools": [{ "name": "Claude", "model": "claude-fable-5", "role": "drafted" }],
  "human_reviewer": { "name": "K. Gowda", "title": "Counsel", "org": "Acme LLP" },
  "review_date": "2026-08-05",
  "review_scope": "full",                // full | partial | facts-only | none-disclosed
  "statement": "Drafted with AI assistance; reviewed and approved by the named human."
}
```

- Schema published as JSON Schema at `schema/attestation.v1.json`; versioned by label suffix if it ever breaks.
- Signing: ES256 via C2PA's standard COSE signing; `stamp keygen` produces a self-signed cert + key with a plain-English explanation of the trust model printed on creation.
- **Trust model honesty (README section, non-negotiable):** a self-signed stamp proves *integrity* (document unmodified since signing) and *claimed identity* — not verified identity. Verifiers display self-signed vs CA-issued distinctly. Overclaiming here would burn the compliance audience permanently.

## Architecture

```
 stamp CLI (Python + c2pa-python)
 ├─ keygen  → org.key / org.pub (ES256 self-signed cert, plain-English trust caveats)
 ├─ sign    → PDF: embed C2PA manifest | DOCX/TXT/MD: sidecar doc.docx.c2pa
 └─ verify  → chain validation + attestation rendering (exit codes for CI use)

 web verifier (static, GitHub Pages)
 └─ c2pa JS/WASM validation in-browser — files never leave the machine (privacy = feature)

 stamp-action (composite GitHub Action)
 └─ signs build artifacts with a key from Actions secrets/OIDC
```

## Tech stack

| Concern | Choice | Why |
|---|---|---|
| CLI | Python 3.10+, **typer** + **c2pa-python** (bindings to c2pa-rs) | Ride the official implementation; never hand-roll manifest bytes |
| Crypto | `cryptography` for keygen/cert; COSE signing via c2pa lib | Standard primitives only |
| Web verifier | Vite + TypeScript + the C2PA JS/WASM SDK, fully static | In-browser verification, zero backend, GitHub Pages hosting |
| Packaging | hatchling + uv; `py.typed`; PyPI name `provenance-stamp`, CLI binary `stamp` | Memorable command |
| Action | composite action in `action/` subdir of same repo | One repo, less sprawl |

**Day-1 spike (before anything else):** validate c2pa-python's PDF embed/extract round-trip on real PDFs (including >50 MB and encrypted ones). If PDF embedding is shaky in the bindings, the fallback is sidecar-first for all formats with PDF embedding as fast-follow — decide by end of day 1, don't fight it for a week.

## Repository layout

```
provenance-stamp/
├── src/stamp/
│   ├── sign.py, verify.py, keygen.py
│   ├── formats/        # pdf.py (embed), sidecar.py (docx/txt/md)
│   ├── assertion.py    # attestation build/validate vs schema
│   └── cli.py
├── schema/attestation.v1.json
├── web/                # verifier (Vite + TS, deployed to Pages by CI)
├── action/             # composite GitHub Action + action.yml
├── tests/              # round-trip, tamper, golden manifests, CLI exit codes
├── docs/               # trust-model.md, article-50.md, formats.md
├── examples/           # signed sample PDFs (one valid, one tampered — for the verifier demo)
└── community files (see standards below)
```

## Engineering & open-source standards

### License & legal

**Apache-2.0** (aligns with c2pa-rs's licensing family and enterprise/compliance audience). `LICENSE` at root, copyright `(c) 2026 Ketrium Labs`. `NOTICE` file crediting the C2PA SDK. No CLA.

### Community files

Same baseline as every ketriumlabs repo, present before the first feature commit: `README.md`, `CONTRIBUTING.md` (dev setup ≤5 commands incl. web/ workspace), `CODE_OF_CONDUCT.md` (Contributor Covenant v2.1), `SECURITY.md` (GitHub Security Advisories; ack ≤72h; **crypto/verification bugs are always HIGH**), `CHANGELOG.md` (Keep a Changelog), `.github/ISSUE_TEMPLATE/` (bug/feature YAML forms), PR template, `dependabot.yml` (pip + npm + github-actions, weekly grouped), `.editorconfig`, `.gitignore` (keys! `*.key` ignored globally). Discussions on; squash-merge; branch protection; `good first issue` seeded.

### README structure

One-liner + GIF (sign → drag into verifier → green ticks) → badges → **Quickstart** (`pip install provenance-stamp; stamp keygen; stamp sign`) → why/Article 50 context → **trust model: what a self-signed stamp does and does NOT prove** → formats table (embedded vs sidecar, honestly labeled) → CI usage → roadmap (TSA timestamping, CA integration) → contributing/license.

### Versioning & releases

SemVer from `0.1.0`; Conventional Commits; **release-please** → PyPI Trusted Publishing (OIDC) + attestations + signed tags. Web verifier deploys to Pages on every main merge (it's stateless). **Dogfood rule: every release artifact of this repo is itself stamped/attested — our provenance story must be exemplary or the product is a joke.**

### CI/CD

`ci.yml`: ruff + mypy --strict + pytest (coverage ≥85% on sign/verify/assertion) on Python 3.10–3.13, ubuntu/macos/windows (file handling + native c2pa wheels differ per OS); web/: Biome + vitest + build. `codeql.yml` weekly (Python + JS). `pip-audit`/`pnpm audit` warn-only pre-1.0. Actions SHA-pinned, minimal permissions. Pages deploy workflow separate.

### Toolchain

Python: `src/` layout, ruff, mypy --strict, pytest, pre-commit. Web: pnpm, TypeScript strict, Biome, vitest.

## Testing strategy

- **Round-trip:** sign → verify for every format; assert attestation fields survive byte-exact.
- **Tamper tests:** flip one byte in a signed PDF → verify fails with the right error; edit sidecar'd source doc → fails.
- **Golden manifests:** committed known-good manifest fixtures; verification output snapshot-tested (guards against c2pa dependency bumps silently changing behavior).
- **Cross-verifier check (manual, pre-release):** signed sample validates in at least one third-party C2PA verifier — interoperability *is* the pitch.
- **CLI contract:** exit codes (0 valid / 1 invalid / 2 error) tested — CI users depend on them.
- **Web:** vitest unit + a Playwright smoke (drag fixture file, expect green ticks) on the built static site.

## Build plan — milestones

**M0 — Scaffold + spike (day 1).** Community baseline, CI green, and the **PDF embed/extract spike** (see stack). *DoD: go/no-go decision on embedded-PDF vs sidecar-first recorded in `docs/adr-001-pdf-embedding.md`.*

**M1 — Sign/verify core (days 2–3).** Keygen, attestation assertion, sign + verify for PDF (per M0 decision), exit-code contract. *DoD: round-trip + tamper tests green on 3 OSes.*

**M2 — Web verifier (day 4).** Static drag-and-drop page, chain rendered nicely, self-signed vs CA-issued shown distinctly, deployed to Pages. *DoD: tampered example fixture shows red, valid one green, in a recorded demo.*

**M3 — More formats + CI story (day 5).** DOCX/TXT sidecar support; the GitHub Action stamping a doc in a demo workflow. *DoD: action used by this very repo to stamp its own release notes PDF.*

**M4 — Compliance content (day 6).** `docs/article-50.md`: "How to comply with AI disclosure rules in 5 minutes" — doubles as SEO riding Article 50 searches. README trust-model section reviewed for overclaim. *DoD: launch checklist ticked.*

**M5 — Launch (day 7).** `v0.1.0` on PyPI. Show HN; r/legaltech; **LinkedIn post is the primary channel** (this audience lives there, not HN) aimed at compliance officers; tag C2PA community folks respectfully (allies, not competitors).

### Launch checklist

- [ ] Quickstart verified on clean machines (win/mac/linux)
- [ ] Verifier live on Pages with valid + tampered examples linked from README
- [ ] Community files present; `good first issue` seeded (DOCX embedding research is one)
- [ ] `v0.1.0` on PyPI with attestation; release artifacts themselves stamped
- [ ] Cross-verifier interop check passed
- [ ] LinkedIn + HN drafts reviewed; honest trust-model first comment ready

## Post-launch

RFC 3161 timestamping (proves *when*), CA-issued cert workflow docs, Google Docs/Word add-in exploration, `stamp` pre-commit hook, org key rotation guide. Watch the C2PA spec's text-document work and align rather than diverge.

**Maintenance policy:** weekly triage; crypto reports handled as HIGH per SECURITY.md; scoped small.

## Sequence position

**Next after killcord.** Different audience (legal/compliance/LinkedIn) — broadens reach beyond HN, strongest real-world-benefit story, timed to EU AI Act enforcement.
