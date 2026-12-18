from __future__ import annotations

import re
from pathlib import Path

from app.core.exceptions import PrivacyPolicyError

_SAFE_SEGMENT_RE = re.compile(r"[^A-Za-z0-9._-]")


def sanitize_filename(name: str) -> str:
    cleaned = _SAFE_SEGMENT_RE.sub("_", name.strip())
    if not cleaned or cleaned in {".", ".."}:
        raise PrivacyPolicyError("Invalid filename.")
    return cleaned


def resolve_safe_local_path(base_dir: Path, *parts: str) -> Path:
    """Resolve a path strictly inside base_dir, preventing path traversal."""
    base_resolved = base_dir.resolve()
    safe_parts = [sanitize_filename(p) for p in parts]
    candidate = base_resolved.joinpath(*safe_parts).resolve()
    if candidate != base_resolved and base_resolved not in candidate.parents:
        raise PrivacyPolicyError("Path traversal outside local storage directory is forbidden.")
    candidate.parent.mkdir(parents=True, exist_ok=True)
    return candidate
