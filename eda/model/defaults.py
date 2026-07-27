"""Default Property values when a Block is placed from a Kind.

Every Property is always present; placing a Block type-defaults them.
Spec: .scratch/eda-sandbox-build-ready/assets/property-defaults.md
"""

from __future__ import annotations

from .kinds import (
    INITIATOR_KIND,
    SWITCH_KIND,
    TARGET_KIND,
    Block,
    InitiatorProps,
    InitiatorSocketBlock,
    SwitchBlock,
    SwitchProps,
    TargetProps,
    TargetSocketBlock,
)

_ROLE_SLUG = {INITIATOR_KIND: "init", TARGET_KIND: "tgt"}


def default_name(kind: str, index: int) -> str:
    """Per-Design name slug: role prefix + running index (e.g. init0, tgt0)."""
    try:
        return f"{_ROLE_SLUG[kind]}{index}"
    except KeyError:
        raise ValueError(f"unknown kind: {kind!r}") from None


def make_default_block(
    kind: str,
    *,
    id: str,
    index: int,
    x: float = 0.0,
    y: float = 0.0,
) -> Block:
    """Build a Block with all Properties defaulted for the given Kind."""
    if kind == SWITCH_KIND:
        return SwitchBlock(id=id, x=x, y=y, properties=SwitchProps(), links=[])
    name = default_name(kind, index)
    if kind == INITIATOR_KIND:
        return InitiatorSocketBlock(id=id, x=x, y=y, properties=InitiatorProps(name=name))
    if kind == TARGET_KIND:
        return TargetSocketBlock(id=id, x=x, y=y, properties=TargetProps(name=name))
    raise ValueError(f"unknown kind: {kind!r}")
