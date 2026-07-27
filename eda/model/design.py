"""The Design aggregate: Blocks + Wires, with structural validation.

Wire rules: .scratch/eda-sandbox-build-ready/assets/wire-lifecycle-rules.md
Export shape: .scratch/eda-sandbox-build-ready/assets/design-export-shape.md

Allowed directed pairs (fields keep names initiator/target for export):
  InitiatorSocket -> TargetSocket
  InitiatorSocket -> Switch
  Switch -> TargetSocket
"""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator

from .kinds import INITIATOR_KIND, SWITCH_KIND, TARGET_KIND, Block

# (source_kind, sink_kind) — Wire.initiator / Wire.target field roles.
_ALLOWED_WIRE_PAIRS: frozenset[tuple[str, str]] = frozenset(
    {
        (INITIATOR_KIND, TARGET_KIND),
        (INITIATOR_KIND, SWITCH_KIND),
        (SWITCH_KIND, TARGET_KIND),
    }
)


def wire_pair_allowed(source_kind: str, sink_kind: str) -> bool:
    return (source_kind, sink_kind) in _ALLOWED_WIRE_PAIRS


class Wire(BaseModel):
    id: str
    initiator: str  # directed source block id
    target: str  # directed sink block id


class Design(BaseModel):
    schema_version: int = 1
    name: str = "untitled"
    blocks: list[Block] = Field(default_factory=list)
    wires: list[Wire] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_structure(self) -> "Design":
        by_id: dict[str, Block] = {}
        for block in self.blocks:
            if block.id in by_id:
                raise ValueError(f"duplicate block id: {block.id}")
            by_id[block.id] = block

        seen_wire_ids: set[str] = set()
        seen_pairs: set[tuple[str, str]] = set()
        for wire in self.wires:
            if wire.id in seen_wire_ids:
                raise ValueError(f"duplicate wire id: {wire.id}")
            seen_wire_ids.add(wire.id)

            if wire.initiator not in by_id:
                raise ValueError(f"wire {wire.id}: unknown initiator {wire.initiator!r}")
            if wire.target not in by_id:
                raise ValueError(f"wire {wire.id}: unknown target {wire.target!r}")

            src_kind = by_id[wire.initiator].kind
            dst_kind = by_id[wire.target].kind
            if not wire_pair_allowed(src_kind, dst_kind):
                raise ValueError(
                    f"wire {wire.id}: illegal pair {src_kind} -> {dst_kind}"
                )

            pair = (wire.initiator, wire.target)
            if pair in seen_pairs:
                raise ValueError(f"duplicate wire for pair {pair}")
            seen_pairs.add(pair)

        return self
