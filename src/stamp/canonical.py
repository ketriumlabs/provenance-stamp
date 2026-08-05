"""Minimal RFC 8785-style canonical JSON: sorted keys, compact separators,
UTF-8 bytes. Used so the bytes actually signed by the JWS are deterministic
and independently reproducible by a verifier re-serializing the same dict.
"""

from __future__ import annotations

from typing import Any


def _encode(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        raise TypeError("floats are not allowed in canonical JSON here — use strings for exactness")
    if isinstance(value, str):
        import json

        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_encode(v) for v in value) + "]"
    if isinstance(value, dict):
        items = sorted(value.items(), key=lambda kv: kv[0])
        body = ",".join(f"{_encode(k)}:{_encode(v)}" for k, v in items)
        return "{" + body + "}"
    raise TypeError(f"Cannot canonicalize value of type {type(value)!r}")


def canonical_json(value: dict[str, Any]) -> bytes:
    return _encode(value).encode("utf-8")
