"""QUndoCommand subclasses for Sandbox History (UI layer only)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from PySide6.QtGui import QUndoCommand

from ..model.design import Design, Wire
from ..model.kinds import Block

if TYPE_CHECKING:
    from .sandbox_view import SandboxScene
    from ..topology import TopologyPlan


class AddBlockCommand(QUndoCommand):
    def __init__(self, scene: SandboxScene, kind: str) -> None:
        super().__init__(f"Add {kind}")
        self._scene = scene
        self._kind = kind
        self._block: Block | None = None

    def redo(self) -> None:
        if self._block is None:
            item = self._scene.add_block(self._kind)
            self._block = item.block.model_copy(deep=True)
            self._scene.clearSelection()
            item.setSelected(True)
        else:
            self._scene.insert_block(self._block, select=True)

    def undo(self) -> None:
        assert self._block is not None
        self._scene.remove_block_by_id(self._block.id)


class CreateWireCommand(QUndoCommand):
    def __init__(self, scene: SandboxScene, src_id: str, dst_id: str) -> None:
        super().__init__("Create wire")
        self._scene = scene
        self._src_id = src_id
        self._dst_id = dst_id
        self._wire: Wire | None = None

    def redo(self) -> None:
        if self._wire is None:
            self._wire = self._scene.create_wire_between(self._src_id, self._dst_id)
        else:
            self._scene.insert_wire(self._wire)

    def undo(self) -> None:
        assert self._wire is not None
        self._scene.remove_wire_by_id(self._wire.id)


class MoveBlocksCommand(QUndoCommand):
    def __init__(
        self,
        scene: SandboxScene,
        before: dict[str, tuple[float, float]],
        after: dict[str, tuple[float, float]],
    ) -> None:
        super().__init__("Move blocks")
        self._scene = scene
        self._before = before
        self._after = after

    def redo(self) -> None:
        self._scene.set_block_positions(self._after)

    def undo(self) -> None:
        self._scene.set_block_positions(self._before)


class DeleteSelectionCommand(QUndoCommand):
    def __init__(self, scene: SandboxScene) -> None:
        super().__init__("Delete selection")
        self._scene = scene
        blocks = scene.selected_blocks()
        block_ids = {b.block.id for b in blocks}
        self._blocks: list[Block] = [b.block.model_copy(deep=True) for b in blocks]
        wires: list[Wire] = []
        seen: set[str] = set()
        for item in blocks:
            for witem in item.wires():
                if witem.wire.id not in seen:
                    seen.add(witem.wire.id)
                    wires.append(witem.wire.model_copy(deep=True))
        # Also wires that only touch deleted blocks via the other end — covered above.
        self._wires = wires
        self._block_ids = block_ids

    def redo(self) -> None:
        self._scene.remove_blocks_by_ids(self._block_ids)

    def undo(self) -> None:
        for block in self._blocks:
            self._scene.insert_block(block, select=False)
        for wire in self._wires:
            self._scene.insert_wire(wire)
        self._scene.clearSelection()


class SetPropertyCommand(QUndoCommand):
    def __init__(
        self,
        scene: SandboxScene,
        block_id: str,
        field: str,
        old: Any,
        new: Any,
    ) -> None:
        super().__init__(f"Set {field}")
        self._scene = scene
        self._block_id = block_id
        self._field = field
        self._old = old
        self._new = new

    def redo(self) -> None:
        self._scene.set_block_property(self._block_id, self._field, self._new)

    def undo(self) -> None:
        self._scene.set_block_property(self._block_id, self._field, self._old)


class ConnectNetworkCommand(QUndoCommand):
    def __init__(self, scene: SandboxScene, before: Design, plan: TopologyPlan) -> None:
        super().__init__("Connect Network")
        self._scene = scene
        self._before = before.model_copy(deep=True)
        self._plan = plan
        self._after: Design | None = None

    def redo(self) -> None:
        if self._after is None:
            self._scene.apply_topology(self._plan)
            self._after = self._scene.to_design(self._before.name).model_copy(deep=True)
        else:
            self._scene.restore_design(self._after)

    def undo(self) -> None:
        self._scene.restore_design(self._before)
