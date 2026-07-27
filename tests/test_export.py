import json

import pytest
from pydantic import ValidationError

from eda.io.export import export_design
from eda.model.defaults import make_default_block
from eda.model.design import Design, Wire


def build_sample() -> Design:
    init = make_default_block("InitiatorSocket", id="blk-1", index=0, x=120.0, y=80.0)
    tgt = make_default_block("TargetSocket", id="blk-2", index=0, x=400.0, y=80.0)
    wire = Wire(id="wire-1", initiator="blk-1", target="blk-2")
    return Design(name="sample", blocks=[init, tgt], wires=[wire])


def test_export_matches_spec_shape(tmp_path):
    path = export_design(build_sample(), tmp_path / "design.json")
    data = json.loads(path.read_text())

    assert data["schema_version"] == 1
    assert data["name"] == "sample"
    assert [b["kind"] for b in data["blocks"]] == ["InitiatorSocket", "TargetSocket"]

    init_props = data["blocks"][0]["properties"]
    assert init_props == {
        "name": "init0",
        "protocol": "AXI",
        "data_width_bits": 0.0,
        "enabled": False,
    }

    tgt_props = data["blocks"][1]["properties"]
    assert tgt_props == {
        "name": "tgt0",
        "protocol": "AXI",
        "data_width_bits": 0.0,
        "base_address": "",
    }

    assert data["wires"] == [{"id": "wire-1", "initiator": "blk-1", "target": "blk-2"}]


def test_reject_reversed_wire_role():
    init = make_default_block("InitiatorSocket", id="blk-1", index=0)
    tgt = make_default_block("TargetSocket", id="blk-2", index=0)
    # target -> initiator is illegal
    with pytest.raises(ValidationError):
        Design(blocks=[init, tgt], wires=[Wire(id="w", initiator="blk-2", target="blk-1")])


def test_reject_duplicate_wire_pair():
    init = make_default_block("InitiatorSocket", id="blk-1", index=0)
    tgt = make_default_block("TargetSocket", id="blk-2", index=0)
    with pytest.raises(ValidationError):
        Design(
            blocks=[init, tgt],
            wires=[
                Wire(id="w1", initiator="blk-1", target="blk-2"),
                Wire(id="w2", initiator="blk-1", target="blk-2"),
            ],
        )


def test_switch_exports_with_empty_links(tmp_path):
    init = make_default_block("InitiatorSocket", id="blk-1", index=0, x=120.0, y=80.0)
    tgt = make_default_block("TargetSocket", id="blk-2", index=0, x=400.0, y=80.0)
    sw = make_default_block("Switch", id="blk-3", index=0, x=260.0, y=200.0)
    design = Design(
        name="with-switch",
        blocks=[init, tgt, sw],
        wires=[Wire(id="wire-1", initiator="blk-1", target="blk-2")],
    )
    path = export_design(design, tmp_path / "design.json")
    data = json.loads(path.read_text())

    assert [b["kind"] for b in data["blocks"]] == [
        "InitiatorSocket",
        "TargetSocket",
        "Switch",
    ]
    switch = data["blocks"][2]
    assert switch["id"] == "blk-3"
    assert switch["properties"] == {}
    assert switch["links"] == []
    assert data["wires"] == [{"id": "wire-1", "initiator": "blk-1", "target": "blk-2"}]
