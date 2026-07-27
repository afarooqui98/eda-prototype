import pytest
from pydantic import ValidationError

from eda.model.defaults import make_default_block
from eda.model.design import Design, Wire, wire_pair_allowed
from eda.model.kinds import INITIATOR_KIND, SWITCH_KIND, TARGET_KIND
from eda.topology import (
    LEFT_X,
    MID_X,
    RIGHT_X,
    TopologyError,
    TopologyType,
    build_topology,
)


def test_wire_pair_allowed():
    assert wire_pair_allowed(INITIATOR_KIND, TARGET_KIND)
    assert wire_pair_allowed(INITIATOR_KIND, SWITCH_KIND)
    assert wire_pair_allowed(SWITCH_KIND, TARGET_KIND)
    assert not wire_pair_allowed(TARGET_KIND, INITIATOR_KIND)
    assert not wire_pair_allowed(SWITCH_KIND, SWITCH_KIND)
    assert not wire_pair_allowed(SWITCH_KIND, INITIATOR_KIND)


def test_design_accepts_switch_endpoints():
    init = make_default_block("InitiatorSocket", id="blk-1", index=0)
    tgt = make_default_block("TargetSocket", id="blk-2", index=0)
    sw = make_default_block("Switch", id="blk-3", index=0)
    sw.links = ["wire-1", "wire-2"]
    design = Design(
        blocks=[init, tgt, sw],
        wires=[
            Wire(id="wire-1", initiator="blk-1", target="blk-3"),
            Wire(id="wire-2", initiator="blk-3", target="blk-2"),
        ],
    )
    assert len(design.wires) == 2


def test_design_rejects_illegal_switch_pair():
    init = make_default_block("InitiatorSocket", id="blk-1", index=0)
    sw = make_default_block("Switch", id="blk-3", index=0)
    with pytest.raises(ValidationError):
        Design(
            blocks=[init, sw],
            wires=[Wire(id="w", initiator="blk-3", target="blk-1")],
        )


def test_star_topology_two_by_two():
    init0 = make_default_block("InitiatorSocket", id="blk-1", index=0)
    init1 = make_default_block("InitiatorSocket", id="blk-2", index=1)
    tgt0 = make_default_block("TargetSocket", id="blk-3", index=0)
    tgt1 = make_default_block("TargetSocket", id="blk-4", index=1)
    plan = build_topology(
        TopologyType.STAR,
        [init0, init1, tgt0, tgt1],
        next_block_id=5,
        next_wire_id=0,
        switch_index=0,
    )

    assert plan.positions["blk-1"][0] == LEFT_X
    assert plan.positions["blk-2"][0] == LEFT_X
    assert plan.positions["blk-3"][0] == RIGHT_X
    assert plan.positions["blk-4"][0] == RIGHT_X
    assert len(plan.switches) == 1
    switch = plan.switches[0]
    assert switch.id == "blk-5"
    assert switch.x == MID_X
    assert len(plan.wires) == 4
    assert len(switch.links) == 4
    assert set(switch.links) == {w.id for w in plan.wires}

    sources = {(w.initiator, w.target) for w in plan.wires}
    assert ("blk-1", "blk-5") in sources
    assert ("blk-2", "blk-5") in sources
    assert ("blk-5", "blk-3") in sources
    assert ("blk-5", "blk-4") in sources

    # Round-trip through Design validation
    sockets = [init0, init1, tgt0, tgt1]
    for b in sockets:
        x, y = plan.positions[b.id]
        b.x, b.y = x, y
    Design(blocks=[*sockets, switch], wires=plan.wires)


def test_crossbar_topology_two_by_two():
    init0 = make_default_block("InitiatorSocket", id="blk-1", index=0)
    init1 = make_default_block("InitiatorSocket", id="blk-2", index=1)
    tgt0 = make_default_block("TargetSocket", id="blk-3", index=0)
    tgt1 = make_default_block("TargetSocket", id="blk-4", index=1)
    plan = build_topology(
        TopologyType.CROSSBAR,
        [init0, init1, tgt0, tgt1],
        next_block_id=5,
        next_wire_id=0,
        switch_index=0,
    )

    assert plan.positions["blk-1"][0] == LEFT_X
    assert plan.positions["blk-2"][0] == LEFT_X
    assert plan.positions["blk-3"][0] == RIGHT_X
    assert plan.positions["blk-4"][0] == RIGHT_X
    assert plan.switches == []
    assert len(plan.wires) == 4

    sources = {(w.initiator, w.target) for w in plan.wires}
    assert sources == {
        ("blk-1", "blk-3"),
        ("blk-1", "blk-4"),
        ("blk-2", "blk-3"),
        ("blk-2", "blk-4"),
    }

    sockets = [init0, init1, tgt0, tgt1]
    for b in sockets:
        x, y = plan.positions[b.id]
        b.x, b.y = x, y
    Design(blocks=sockets, wires=plan.wires)


@pytest.mark.parametrize("topology_type", [TopologyType.STAR, TopologyType.CROSSBAR])
def test_topology_requires_both_roles(topology_type):
    init = make_default_block("InitiatorSocket", id="blk-1", index=0)
    with pytest.raises(TopologyError, match="TargetSocket"):
        build_topology(
            topology_type,
            [init],
            next_block_id=2,
            next_wire_id=0,
            switch_index=0,
        )

    tgt = make_default_block("TargetSocket", id="blk-2", index=0)
    with pytest.raises(TopologyError, match="InitiatorSocket"):
        build_topology(
            topology_type,
            [tgt],
            next_block_id=3,
            next_wire_id=0,
            switch_index=0,
        )
