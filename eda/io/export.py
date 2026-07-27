"""Export a Design to JSON.

Spec: .scratch/eda-sandbox-build-ready/assets/design-export-shape.md
"""

from __future__ import annotations

from pathlib import Path

from ..model.design import Design


def design_to_json(design: Design) -> str:
    return design.model_dump_json(indent=2)


def export_design(design: Design, path: str | Path) -> Path:
    out = Path(path)
    out.write_text(design_to_json(design), encoding="utf-8")
    return out
