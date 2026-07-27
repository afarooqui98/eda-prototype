"""Network topology builders: layout sockets and wire through Switches."""

from __future__ import annotations

from enum import Enum
from typing import Sequence

from pydantic import BaseModel, Field

from ..model.design import Wire
from ..model.kinds import (
    INITIATOR_KIND,
    TARGET_KIND,
    Block,
    SwitchBlock,
    SwitchProps,
)

LEFT_X = 80.0
RIGHT_X = 520.0
MID_X = 300.0
START_Y = 60.0
ROW_GAP = 100.0
SWITCH_Y_OFFSET = 13.0  # visually center 48px switch vs 74px socket


class TopologyType(str, Enum):
    STAR = "star"
    CROSSBAR = "crossbar"


class TopologyPlan(BaseModel):
    """Result of a topology build: socket moves, new switches, new wires."""

    positions: dict[str, tuple[float, float]] = Field(default_factory=dict)
    switches: list[SwitchBlock] = Field(default_factory=list)
    wires: list[Wire] = Field(default_factory=list)


class TopologyError(ValueError):
    """Raised when a topology cannot be built from the given blocks."""


def build_topology(
    topology_type: TopologyType,
    blocks: Sequence[Block],
    *,
    next_block_id: int,
    next_wire_id: int,
    switch_index: int,
) -> TopologyPlan:
    if topology_type == TopologyType.STAR:
        return _build_star(
            blocks,
            next_block_id=next_block_id,
            next_wire_id=next_wire_id,
            switch_index=switch_index,
        )
    if topology_type == TopologyType.CROSSBAR:
        return _build_crossbar(
            blocks,
            next_wire_id=next_wire_id,
        )
    raise TopologyError(f"unsupported topology type: {topology_type!r}")


def _build_star(
    blocks: Sequence[Block],
    *,
    next_block_id: int,
    next_wire_id: int,
    switch_index: int,
) -> TopologyPlan:
    initiators = [b for b in blocks if b.kind == INITIATOR_KIND]
    targets = [b for b in blocks if b.kind == TARGET_KIND]
    if not initiators:
        raise TopologyError("Connect Network needs at least one InitiatorSocket.")
    if not targets:
        raise TopologyError("Connect Network needs at least one TargetSocket.")

    positions: dict[str, tuple[float, float]] = {}
    for i, block in enumerate(initiators):
        positions[block.id] = (LEFT_X, START_Y + i * ROW_GAP)
    for i, block in enumerate(targets):
        positions[block.id] = (RIGHT_X, START_Y + i * ROW_GAP)

    n = max(len(initiators), len(targets))
    mid_y = START_Y + ((n - 1) * ROW_GAP) / 2.0 + SWITCH_Y_OFFSET
    switch_id = f"blk-{next_block_id}"
    switch = SwitchBlock(
        id=switch_id,
        x=MID_X,
        y=mid_y,
        properties=SwitchProps(),
        links=[],
    )

    wires: list[Wire] = []
    wire_seq = next_wire_id
    link_ids: list[str] = []

    for init in initiators:
        wire_seq += 1
        wid = f"wire-{wire_seq}"
        wires.append(Wire(id=wid, initiator=init.id, target=switch_id))
        link_ids.append(wid)

    for tgt in targets:
        wire_seq += 1
        wid = f"wire-{wire_seq}"
        wires.append(Wire(id=wid, initiator=switch_id, target=tgt.id))
        link_ids.append(wid)

    switch.links = link_ids
    return TopologyPlan(positions=positions, switches=[switch], wires=wires)


def _build_crossbar(
    blocks: Sequence[Block],
    *,
    next_wire_id: int,
) -> TopologyPlan:
    initiators = [b for b in blocks if b.kind == INITIATOR_KIND]
    targets = [b for b in blocks if b.kind == TARGET_KIND]
    if not initiators:
        raise TopologyError("Connect Network needs at least one InitiatorSocket.")
    if not targets:
        raise TopologyError("Connect Network needs at least one TargetSocket.")

    positions: dict[str, tuple[float, float]] = {}
    for i, block in enumerate(initiators):
        positions[block.id] = (LEFT_X, START_Y + i * ROW_GAP)
    for i, block in enumerate(targets):
        positions[block.id] = (RIGHT_X, START_Y + i * ROW_GAP)

    wires: list[Wire] = []
    wire_seq = next_wire_id
    for init in initiators:
        for tgt in targets:
            wire_seq += 1
            wid = f"wire-{wire_seq}"
            wires.append(Wire(id=wid, initiator=init.id, target=tgt.id))

    return TopologyPlan(positions=positions, switches=[], wires=wires)
