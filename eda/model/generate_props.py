"""Generate Kind Props classes from JSON schemas.

Usage::

    python -m eda.model.generate_props

Reads ``eda/model/schemas/<stem>.json`` and writes
``eda/model/schemas/generated/<stem>_generated.py``. Commit the generated
files after schema edits.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Stem → (discriminator kind string, generated Props class name)
STEM_MAP: dict[str, tuple[str, str]] = {
    "initiator_socket": ("InitiatorSocket", "InitiatorPropsGenerated"),
    "target_socket": ("TargetSocket", "TargetPropsGenerated"),
    "switch": ("Switch", "SwitchPropsGenerated"),
}

PRIMITIVES: dict[str, tuple[str, str | None]] = {
    # type_key → (annotation_expr, import_name or None)
    "string": ("str", None),
    "number": ("float", None),
    "integer": ("int", None),
    "boolean": ("bool", None),
}

# Named enum type keys → (class_name, default_expr_prefix)
NAMED_ENUMS: dict[str, str] = {
    "protocol": "Protocol",
}

REQUIRED_PROP_KEYS = {"name", "uservisible", "usersettable", "type", "default"}
NUMERIC_TYPES = {"number", "integer"}

HEADER = '''\
"""AUTO-GENERATED — do not edit by hand.

Regenerate with: python -m eda.model.generate_props
Source: eda/model/schemas/{stem}.json
"""

from __future__ import annotations
'''

# Note: `python -m eda.model.generate_props` imports eda.model first, so
# generated files must already exist (or run: python eda/model/generate_props.py).


def _schemas_dir() -> Path:
    return Path(__file__).resolve().parent / "schemas"


def _generated_dir() -> Path:
    return _schemas_dir() / "generated"


def _format_default(type_key: str, value: Any) -> str:
    if type_key in NAMED_ENUMS:
        enum_cls = NAMED_ENUMS[type_key]
        if not isinstance(value, str):
            raise ValueError(f"enum default must be a string, got {value!r}")
        return f"{enum_cls}.{value}"
    if type_key == "string":
        return repr(str(value))
    if type_key == "boolean":
        return "True" if value else "False"
    if type_key == "integer":
        return str(int(value))
    if type_key == "number":
        # Prefer float literal (0.0) when value is int-like
        return repr(float(value))
    raise ValueError(f"unknown type for default: {type_key!r}")


def _annotation(type_key: str) -> str:
    if type_key in PRIMITIVES:
        return PRIMITIVES[type_key][0]
    if type_key in NAMED_ENUMS:
        return NAMED_ENUMS[type_key]
    raise ValueError(
        f"unknown property type {type_key!r}; "
        f"expected one of {sorted(PRIMITIVES) + sorted(NAMED_ENUMS)}"
    )


def _validate_property(prop: dict[str, Any], *, stem: str) -> None:
    missing = REQUIRED_PROP_KEYS - prop.keys()
    if missing:
        raise ValueError(f"{stem}: property missing keys {sorted(missing)}: {prop}")
    type_key = prop["type"]
    if type_key not in PRIMITIVES and type_key not in NAMED_ENUMS:
        raise ValueError(f"{stem}: unknown type {type_key!r} on {prop['name']!r}")
    for bound in ("min", "max"):
        if bound in prop and type_key not in NUMERIC_TYPES:
            raise ValueError(
                f"{stem}: {bound!r} only allowed on number/integer, "
                f"got type {type_key!r} on {prop['name']!r}"
            )


def _prop_call(prop: dict[str, Any]) -> str:
    type_key = prop["type"]
    parts = [
        f"uservisible={prop['uservisible']!r}",
        f"usersettable={prop['usersettable']!r}",
        f"default={_format_default(type_key, prop['default'])}",
    ]
    if "min" in prop:
        parts.append(f"ge={prop['min']!r}")
    if "max" in prop:
        parts.append(f"le={prop['max']!r}")
    return f"prop({', '.join(parts)})"


def generate_one(stem: str, schema: dict[str, Any]) -> str:
    if stem not in STEM_MAP:
        raise ValueError(f"unknown schema stem {stem!r}; known: {sorted(STEM_MAP)}")
    expected_kind, class_name = STEM_MAP[stem]
    kind = schema.get("kind")
    if kind != expected_kind:
        raise ValueError(
            f"{stem}.json: kind {kind!r} does not match expected {expected_kind!r}"
        )
    properties = schema.get("properties")
    if not isinstance(properties, list):
        raise ValueError(f"{stem}.json: 'properties' must be a list")

    needs_enum = False
    field_lines: list[str] = []
    for prop in properties:
        if not isinstance(prop, dict):
            raise ValueError(f"{stem}: each property must be an object")
        _validate_property(prop, stem=stem)
        if prop["type"] in NAMED_ENUMS:
            needs_enum = True
        ann = _annotation(prop["type"])
        field_lines.append(f"    {prop['name']}: {ann} = {_prop_call(prop)}")

    lines = [HEADER.format(stem=stem)]
    lines.append("from eda.model.kinds.base import PropsBase, prop")
    if needs_enum:
        enum_names = sorted(
            {
                NAMED_ENUMS[p["type"]]
                for p in properties
                if p["type"] in NAMED_ENUMS
            }
        )
        lines.append(f"from eda.model.kinds.enums import {', '.join(enum_names)}")
    lines.append("")
    lines.append("")
    lines.append(f"class {class_name}(PropsBase):")
    if field_lines:
        lines.extend(field_lines)
    else:
        lines.append('    """No user-facing Properties."""')
    lines.append("")
    return "\n".join(lines)


def generate_all(*, schemas_dir: Path | None = None, out_dir: Path | None = None) -> list[Path]:
    schemas_dir = schemas_dir or _schemas_dir()
    out_dir = out_dir or _generated_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    paths = sorted(schemas_dir.glob("*.json"))
    if not paths:
        raise FileNotFoundError(f"no schemas in {schemas_dir}")
    for path in paths:
        stem = path.stem
        schema = json.loads(path.read_text(encoding="utf-8"))
        source = generate_one(stem, schema)
        out_path = out_dir / f"{stem}_generated.py"
        out_path.write_text(source, encoding="utf-8")
        written.append(out_path)
        print(f"wrote {out_path.relative_to(Path(__file__).resolve().parents[1])}")
    return written


def main(argv: list[str] | None = None) -> int:
    del argv  # unused
    try:
        generate_all()
    except Exception as exc:  # noqa: BLE001 — CLI surface
        print(f"generate_props: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
