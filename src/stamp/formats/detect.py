"""Format support declaration.

Per docs/adr-001-pdf-embedding.md, every format in v0.1 — PDF included —
signs via the same sidecar mechanism (stamp/sign.py, stamp/verify.py).
There is no format-specific embedding code yet: `Builder`-based embedding
for PDF is a roadmap item gated on upstream c2pa-rs support, not something
this module fakes. This module exists so `stamp sign` can give a clear
error for genuinely unsupported files rather than silently sidecar-signing
anything handed to it (a `.exe`, a directory, etc.).
"""

from __future__ import annotations

from pathlib import Path

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".markdown"}


def is_supported_format(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_EXTENSIONS
