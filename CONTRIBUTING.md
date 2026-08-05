# Contributing to provenance-stamp

## Dev setup (5 commands)

```bash
git clone https://github.com/ketriumlabs/provenance-stamp.git
cd provenance-stamp
uv venv && source .venv/bin/activate   # or .venv\Scripts\activate on Windows
uv pip install -e ".[dev]"
pytest
```

The `web/` verifier is a separate workspace (pnpm) — see
[`web/README.md`](web/README.md) for its own setup; the Python test suite
above does not require it.

## Before you open a PR

- `ruff check . && ruff format --check .`
- `mypy src/stamp`
- `pytest --cov` — `sign.py`/`verify.py`/`assertion.py`/`jws.py`/`keygen.py`
  should stay above 85% coverage
- If you touched `schema/attestation.v1.json`, it must stay additive-only —
  see `docs/adr-001-pdf-embedding.md` for why the schema is the stable part
  even while the signing backend may change.
- Update `CHANGELOG.md` under `[Unreleased]`

## Crypto and verification changes get extra scrutiny

Anything touching `src/stamp/jws.py`, `src/stamp/keygen.py`, or
`src/stamp/verify.py`'s signature-checking path needs:
1. A tamper test proving the change still rejects a modified document.
2. No silent fallback that treats an unverifiable signature as valid.

See [SECURITY.md](SECURITY.md) — bugs here are always HIGH severity.

## Commit style

[Conventional Commits](https://www.conventionalcommits.org/). PRs are squash-merged.

## Good first issues

DOCX native embedding research, RFC 3161 timestamping exploration, and
`docs/roadmap.md` items are seeded as `good first issue`.
