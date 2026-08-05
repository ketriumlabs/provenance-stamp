# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial scaffold: `attestation.v1` schema, ES256 self-signed keygen, sign/
  verify core for PDF/DOCX/TXT/MD via signed JWS sidecars (see
  `docs/adr-001-pdf-embedding.md` for why sidecar-only in v0.1), CLI with
  exit-code contract, tamper tests, golden manifest fixtures.

### Changed
- **Decision recorded (ADR-001):** v0.1 does not embed manifests into PDFs
  via `c2pa-python`'s `Builder` — that SDK does not support document
  formats in the installed version. Sidecar signing uses a hand-built
  compact JWS (ES256) instead of COSE. See the ADR for the full spike
  writeup and what would need to change to move to native embedding.
