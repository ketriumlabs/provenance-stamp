# Security Policy

## Reporting a Vulnerability

Please **do not** open a public issue for security vulnerabilities.

Report privately via [GitHub Security Advisories](../../security/advisories/new)
for this repository.

## Response SLO

- **Acknowledgement:** within 72 hours.
- **Fix or mitigation plan:** within 14 days for HIGH+ severity findings.

**Crypto and verification bugs are always HIGH severity** — anything that
lets a tampered document verify as valid, lets a signature be forged or
replayed, or misrepresents a self-signed attestation as CA-verified.

## Supported Versions

Only the latest `0.x` minor release is supported pre-1.0.

## Scope

In scope: `src/stamp/` (keygen, sign, verify, assertion, jws, formats, CLI),
the `web/` verifier, and the `action/` composite GitHub Action. Documents
signed by this tool that are later modified by other software are not a
vulnerability in this tool — that's exactly what `stamp verify` is supposed
to detect and report.
