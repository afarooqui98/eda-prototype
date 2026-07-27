import json

import pytest
from pydantic import ValidationError

from eda.io.export import export_design
from eda.io.load import import_design
from eda.model.defaults import make_default_block
from eda.model.design import Design, Wire
from eda.model.kinds import SwitchBlock


def build_sample() -> Design:
    init = make_default_block("InitiatorSocket", id="blk-1", index=0, x=120.0, y=80.0)
    tgt = make_default_block("TargetSocket", id="blk-2", index=0, x=400.0, y=80.0)
    wire = Wire(id="wire-1", initiator="blk-1", target="blk-2")
    return Design(name="sample", blocks=[init, tgt], wires=[wire])


def build_switch_sample() -> Design:
    init = make_default_block("InitiatorSocket", id="blk-1", index=0, x=80.0, y=60.0)
    tgt = make_default_block("TargetSocket", id="blk-2", index=0, x=520.0, y=60.0)
    sw = SwitchBlock(
        id="blk-3",
        kind="Switch",
        x=300.0,
        y=100.0,
        properties={},
        links=["wire-1", "wire-2"],
    )
    wires = [
        Wire(id="wire-1", initiator="blk-1", target="blk-3"),
        Wire(id="wire-2", initiator="blk-3", target="blk-2"),
    ]
    return Design(name="with-switch", blocks=[init, tgt, sw], wires=wires)


def test_import_round_trip(tmp_path):
    path = export_design(build_sample(), tmp_path / "design.json")
    loaded = import_design(path)
    assert loaded.model_dump() == build_sample().model_dump()


def test_import_round_trip_with_switch_links(tmp_path):
    original = build_switch_sample()
    path = export_design(original, tmp_path / "design.json")
    loaded = import_design(path)
    assert loaded.model_dump() == original.model_dump()

    data = json.loads(path.read_text())
    switch = next(b for b in data["blocks"] if b["kind"] == "Switch")
    assert switch["links"] == ["wire-1", "wire-2"]


def test_import_rejects_bad_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValidationError):
        import_design(path)


def test_import_rejects_illegal_wire(tmp_path):
    init = make_default_block("InitiatorSocket", id="blk-1", index=0)
    tgt = make_default_block("TargetSocket", id="blk-2", index=0)
    # Write raw JSON that reverses roles so Pydantic validation fires on import.
    path = tmp_path / "illegal.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "name": "bad",
                "blocks": [init.model_dump(), tgt.model_dump()],
                "wires": [{"id": "w", "initiator": "blk-2", "target": "blk-1"}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValidationError):
        import_design(path)
