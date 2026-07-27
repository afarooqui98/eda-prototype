"""Load a Design from JSON (inverse of export)."""

from __future__ import annotations

from pathlib import Path

from ..model.design import Design


def import_design(path: str | Path) -> Design:
    text = Path(path).read_text(encoding="utf-8")
    return Design.model_validate_json(text)
