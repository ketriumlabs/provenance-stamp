## What this does

<!-- one or two sentences -->

## Checklist

- [ ] Tests added/updated
- [ ] `ruff check . && ruff format --check .` passes
- [ ] `mypy src/stamp` passes
- [ ] `CHANGELOG.md` updated under `[Unreleased]`
- [ ] If `schema/attestation.v1.json` changed, the change is additive-only
- [ ] If this touches `jws.py`/`keygen.py`/`verify.py`'s signature checking:
      a tamper test proves the change still rejects a modified document
