"""Sandbox canvas: free-placed Block items, directed Wire items with arrowheads
to the Target, Selection (multi-Block) / Focus (exactly one), and click-to-wire.

Wire rules: .scratch/eda-sandbox-build-ready/assets/wire-lifecycle-rules.md
Visuals:    .scratch/eda-sandbox-build-ready/assets/initiator-target-visuals.md
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QTimer, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QPainter,
    QPen,
    QPolygonF,
    QTransform,
)
from PySide6.QtWidgets import QGraphicsItem, QGraphicsScene, QGraphicsView

from ..model.defaults import make_default_block
from ..model.design import Design, Wire
from ..model.kinds import INITIATOR_KIND, SWITCH_KIND, TARGET_KIND, Block, SwitchBlock
from ..topology import TopologyPlan
from .commands import CreateWireCommand, DeleteSelectionCommand, MoveBlocksCommand
from .items import BLOCK_H, BLOCK_W, BlockItem, make_block_item

WIRE_COLOR = QColor("#4a4f55")


class WireItem(QGraphicsItem):
    """A directed Wire between two Blocks (socket or switch endpoints)."""

    ARROW = 11.0

    def __init__(self, wire, src: BlockItem, dst: BlockItem) -> None:
        super().__init__()
        self.wire = wire
        self.src = src
        self.dst = dst
        self.setZValue(-1)
        self.setFlag(QGraphicsItem.ItemIsSelectable, False)
        src.add_wire(self)
        dst.add_wire(self)

    def refresh(self) -> None:
        self.prepareGeometryChange()
        self.update()

    def _endpoints(self) -> tuple[QPointF, QPointF]:
        c1 = self.src.center_scene()
        c2 = self.dst.center_scene()
        p1 = self.src.edge_point_toward(c2)
        p2 = self.dst.edge_point_toward(c1)
        return p1, p2

    def boundingRect(self) -> QRectF:
        p1, p2 = self._endpoints()
        return QRectF(p1, p2).normalized().adjusted(-16, -16, 16, 16)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.Antialiasing, True)
        p1, p2 = self._endpoints()
        painter.setPen(QPen(WIRE_COLOR, 2))
        painter.drawLine(p1, p2)

        angle = math.atan2(p2.y() - p1.y(), p2.x() - p1.x())
        a = self.ARROW
        left = QPointF(
            p2.x() - a * math.cos(angle - math.pi / 7),
            p2.y() - a * math.sin(angle - math.pi / 7),
        )
        right = QPointF(
            p2.x() - a * math.cos(angle + math.pi / 7),
            p2.y() - a * math.sin(angle + math.pi / 7),
        )
        painter.setBrush(QBrush(WIRE_COLOR))
        painter.setPen(Qt.NoPen)
        painter.drawPolygon(QPolygonF([p2, left, right]))


class SandboxScene(QGraphicsScene):
    """Owns Block and Wire items and the click-to-wire state machine."""

    focusChanged = Signal(object, int)  # BlockItem|None when |Selection|==1, else None; count
    notify = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setSceneRect(0, 0, 2400, 1600)
        self._counters = {INITIATOR_KIND: 0, TARGET_KIND: 0, SWITCH_KIND: 0}
        self._block_seq = 0
        self._wire_seq = 0
        self._place_seq = 0
        self.wire_mode = False
        self._pending: BlockItem | None = None
        self.undo_stack = None  # set by MainWindow
        self.snap_enabled = False
        self.GRID = 26  # same pitch as SandboxView backdrop
        self._move_before: dict[str, tuple[float, float]] | None = None
        self._applying_positions = False
        self.selectionChanged.connect(self._on_selection_changed)

    def snap_xy(self, x: float, y: float) -> tuple[float, float]:
        g = float(self.GRID)
        return round(x / g) * g, round(y / g) * g

    def nudge_step(self) -> float:
        return float(self.GRID) if self.snap_enabled else 1.0

    def add_block(self, kind: str) -> BlockItem:
        self._block_seq += 1
        index = self._counters[kind]
        self._counters[kind] += 1
        cols = 4
        col = self._place_seq % cols
        row = self._place_seq // cols
        self._place_seq += 1
        block = make_default_block(
            kind,
            id=f"blk-{self._block_seq}",
            index=index,
            x=40.0 + col * (BLOCK_W + 40.0),
            y=40.0 + row * (BLOCK_H + 40.0),
        )
        item = make_block_item(block)
        self.addItem(item)
        if self.snap_enabled:
            sx, sy = self.snap_xy(float(item.pos().x()), float(item.pos().y()))
            item.setPos(sx, sy)
            item.sync_position()
        return item

    def apply_topology(self, plan: TopologyPlan) -> None:
        """Replace wires/switches and reposition sockets per a TopologyPlan."""
        self._clear_pending()
        self.clearSelection()

        for wire in list(self._wire_items()):
            self._remove_wire(wire)

        for item in list(self._block_items()):
            if item.role == SWITCH_KIND:
                self.removeItem(item)

        by_id = {it.block.id: it for it in self._block_items()}
        for block_id, (x, y) in plan.positions.items():
            item = by_id.get(block_id)
            if item is None:
                continue
            item.setPos(x, y)
            item.sync_position()

        for switch in plan.switches:
            item = make_block_item(switch)
            self.addItem(item)
            by_id[switch.id] = item
            self._counters[SWITCH_KIND] += 1
            self._block_seq = max(self._block_seq, self._id_key(switch.id))

        for wire in plan.wires:
            src = by_id[wire.initiator]
            dst = by_id[wire.target]
            self.addItem(WireItem(wire, src, dst))
            self._wire_seq = max(self._wire_seq, self._id_key(wire.id))
            self._attach_link_to_switches(wire)

        self._on_selection_changed()
        self.notify.emit(
            f"Connected network: {len(plan.switches)} switch(es), {len(plan.wires)} wire(s)."
        )

    def next_block_id(self) -> int:
        return self._block_seq + 1

    def next_wire_id(self) -> int:
        return self._wire_seq

    def switch_index(self) -> int:
        return self._counters[SWITCH_KIND]

    def _block_items(self) -> list[BlockItem]:
        return [it for it in self.items() if isinstance(it, BlockItem)]

    def _wire_items(self) -> list[WireItem]:
        return [it for it in self.items() if isinstance(it, WireItem)]

    def set_wire_mode(self, enabled: bool) -> None:
        self.wire_mode = enabled
        self._clear_pending()
        drag = QGraphicsView.NoDrag if enabled else QGraphicsView.RubberBandDrag
        for view in self.views():
            view.setDragMode(drag)
        if enabled:
            self.clearSelection()
            self.notify.emit("Wire mode: click an Initiator, then a Target.")
        else:
            self.notify.emit("Select mode.")

    def _clear_pending(self) -> None:
        if self._pending is not None:
            self._pending.set_pending(False)
            self._pending = None

    def selected_blocks(self) -> list[BlockItem]:
        return [it for it in self.selectedItems() if isinstance(it, BlockItem)]

    def _on_selection_changed(self) -> None:
        selected = self.selected_blocks()
        focus = selected[0] if len(selected) == 1 else None
        self.focusChanged.emit(focus, len(selected))

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self.wire_mode:
            item = self.itemAt(event.scenePos(), QTransform())
            block = item if isinstance(item, BlockItem) else None
            if block is not None and event.modifiers() & Qt.ShiftModifier:
                block.setSelected(not block.isSelected())
                event.accept()
                return
        if self.wire_mode and event.button() == Qt.LeftButton:
            item = self.itemAt(event.scenePos(), QTransform())
            block = item if isinstance(item, BlockItem) else None
            if block is None:
                self._clear_pending()
            elif self._pending is None:
                if block.role == INITIATOR_KIND:
                    self._pending = block
                    block.set_pending(True)
                    self.notify.emit("Now click a TargetSocket to complete the wire.")
                else:
                    self.notify.emit("Wires must start at an InitiatorSocket.")
            else:
                if block.role == TARGET_KIND:
                    self._request_wire(self._pending, block)
                else:
                    self.notify.emit("Wires must end at a TargetSocket.")
            event.accept()
            return
        super().mousePressEvent(event)
        if (
            event.button() == Qt.LeftButton
            and not self.wire_mode
            and not (event.modifiers() & Qt.ShiftModifier)
        ):
            selected = self.selected_blocks()
            if selected:
                self._move_before = {
                    b.block.id: (float(b.pos().x()), float(b.pos().y())) for b in selected
                }
            else:
                self._move_before = None

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        if (
            event.button() == Qt.LeftButton
            and self._move_before is not None
            and not self._applying_positions
        ):
            after = {
                bid: (float(it.pos().x()), float(it.pos().y()))
                for bid, it in (
                    (bid, self.block_item_by_id(bid)) for bid in self._move_before
                )
                if it is not None
            }
            if after and after != self._move_before and self.undo_stack is not None:
                self.undo_stack.push(
                    MoveBlocksCommand(self, self._move_before, after)
                )
            elif after and after != self._move_before:
                self.set_block_positions(after)
            self._move_before = None

    def _request_wire(self, src: BlockItem, dst: BlockItem) -> None:
        pair = (src.block.id, dst.block.id)
        for w in self._wire_items():
            if (w.src.block.id, w.dst.block.id) == pair:
                self.notify.emit("That Initiator -> Target wire already exists.")
                self._clear_pending()
                return
        if self.undo_stack is not None:
            self.undo_stack.push(CreateWireCommand(self, src.block.id, dst.block.id))
        else:
            self.create_wire_between(src.block.id, dst.block.id)
        self._clear_pending()

    def create_wire_between(self, src_id: str, dst_id: str) -> Wire:
        src = self.block_item_by_id(src_id)
        dst = self.block_item_by_id(dst_id)
        assert src is not None and dst is not None
        self._wire_seq += 1
        wire = Wire(id=f"wire-{self._wire_seq}", initiator=src_id, target=dst_id)
        self.addItem(WireItem(wire, src, dst))
        self._attach_link_to_switches(wire)
        src_name = getattr(src.block.properties, "name", src.block.id)
        dst_name = getattr(dst.block.properties, "name", dst.block.id)
        self.notify.emit(f"Wired {src_name} -> {dst_name}.")
        return wire

    def insert_wire(self, wire: Wire) -> None:
        src = self.block_item_by_id(wire.initiator)
        dst = self.block_item_by_id(wire.target)
        if src is None or dst is None:
            return
        self.addItem(WireItem(wire.model_copy(deep=True), src, dst))
        self._wire_seq = max(self._wire_seq, self._id_key(wire.id))
        self._attach_link_to_switches(wire)

    def remove_wire_by_id(self, wire_id: str) -> None:
        for w in list(self._wire_items()):
            if w.wire.id == wire_id:
                self._remove_wire(w)
                return

    def block_item_by_id(self, block_id: str) -> BlockItem | None:
        for item in self._block_items():
            if item.block.id == block_id:
                return item
        return None

    def insert_block(self, block: Block, *, select: bool = False) -> BlockItem:
        item = make_block_item(block.model_copy(deep=True))
        self.addItem(item)
        self._block_seq = max(self._block_seq, self._id_key(block.id))
        self._counters[block.kind] = self._counters.get(block.kind, 0) + 1
        if select:
            self.clearSelection()
            item.setSelected(True)
        return item

    def remove_block_by_id(self, block_id: str) -> None:
        self.remove_blocks_by_ids({block_id})

    def remove_blocks_by_ids(self, block_ids: set[str]) -> None:
        for item in list(self._block_items()):
            if item.block.id not in block_ids:
                continue
            for wire in item.wires():
                self._remove_wire(wire)
            if self._pending is item:
                self._clear_pending()
            kind = item.block.kind
            self.removeItem(item)
            self._counters[kind] = max(0, self._counters.get(kind, 0) - 1)
        self._on_selection_changed()

    def set_block_positions(self, positions: dict[str, tuple[float, float]]) -> None:
        self._applying_positions = True
        try:
            for block_id, (x, y) in positions.items():
                item = self.block_item_by_id(block_id)
                if item is None:
                    continue
                item.setPos(x, y)
                item.sync_position()
        finally:
            self._applying_positions = False

    def apply_layout(self, after: dict[str, tuple[float, float]], label: str = "Layout") -> None:
        """Move Selection to `after` (optionally snapped) as one History gesture."""
        if not after:
            return
        if self.snap_enabled:
            after = {bid: self.snap_xy(x, y) for bid, (x, y) in after.items()}
        before = {
            bid: (float(it.pos().x()), float(it.pos().y()))
            for bid, it in ((bid, self.block_item_by_id(bid)) for bid in after)
            if it is not None
        }
        if before == after:
            return
        if self.undo_stack is not None:
            cmd = MoveBlocksCommand(self, before, after)
            cmd.setText(label)
            self.undo_stack.push(cmd)
        else:
            self.set_block_positions(after)

    def set_block_property(self, block_id: str, field: str, value) -> None:
        from pydantic import ValidationError

        item = self.block_item_by_id(block_id)
        if item is None:
            return
        try:
            setattr(item.block.properties, field, value)
        except ValidationError:
            return
        item.update()
        selected = self.selected_blocks()
        if len(selected) == 1 and selected[0] is item:
            self.focusChanged.emit(item, 1)

    def restore_design(self, design: Design) -> None:
        """Replace scene contents from a Design without import notify / stack clear."""
        self._clear_pending()
        self.clearSelection()
        for wire in list(self._wire_items()):
            self._remove_wire(wire)
        for item in list(self._block_items()):
            self.removeItem(item)

        by_id: dict[str, BlockItem] = {}
        for block in design.blocks:
            item = make_block_item(block.model_copy(deep=True))
            self.addItem(item)
            by_id[block.id] = item

        for wire in design.wires:
            src = by_id[wire.initiator]
            dst = by_id[wire.target]
            self.addItem(WireItem(wire.model_copy(deep=True), src, dst))

        self._block_seq = max((self._id_key(b.id) for b in design.blocks), default=0)
        self._wire_seq = max((self._id_key(w.id) for w in design.wires), default=0)
        self._counters = {INITIATOR_KIND: 0, TARGET_KIND: 0, SWITCH_KIND: 0}
        for block in design.blocks:
            self._counters[block.kind] = self._counters.get(block.kind, 0) + 1
        self._place_seq = len(design.blocks)
        self._on_selection_changed()

    def _attach_link_to_switches(self, wire: Wire) -> None:
        for item in self._block_items():
            if item.role != SWITCH_KIND:
                continue
            block = item.block
            assert isinstance(block, SwitchBlock)
            if wire.initiator == block.id or wire.target == block.id:
                if wire.id not in block.links:
                    block.links.append(wire.id)

    def _detach_link_from_switches(self, wire: Wire) -> None:
        for item in self._block_items():
            if item.role != SWITCH_KIND:
                continue
            block = item.block
            assert isinstance(block, SwitchBlock)
            if wire.id in block.links:
                block.links = [lid for lid in block.links if lid != wire.id]

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.delete_selected()
            event.accept()
            return
        if event.key() == Qt.Key_Escape:
            self._clear_pending()
            self.clearSelection()
            event.accept()
            return
        delta = {
            Qt.Key_Left: (-1, 0),
            Qt.Key_Right: (1, 0),
            Qt.Key_Up: (0, -1),
            Qt.Key_Down: (0, 1),
        }.get(event.key())
        if delta is not None and not self.wire_mode:
            if self.nudge_selected(delta[0], delta[1]):
                event.accept()
                return
        super().keyPressEvent(event)

    def select_all_blocks(self) -> None:
        self.clearSelection()
        for item in self._block_items():
            item.setSelected(True)

    def nudge_selected(self, dx_steps: int, dy_steps: int) -> bool:
        items = self.selected_blocks()
        if not items:
            return False
        step = self.nudge_step()
        before = {
            it.block.id: (float(it.pos().x()), float(it.pos().y())) for it in items
        }
        after = {
            bid: (x + dx_steps * step, y + dy_steps * step)
            for bid, (x, y) in before.items()
        }
        if self.snap_enabled:
            after = {bid: self.snap_xy(x, y) for bid, (x, y) in after.items()}
        if after == before:
            return False
        if self.undo_stack is not None:
            cmd = MoveBlocksCommand(self, before, after)
            cmd.setText("Nudge")
            self.undo_stack.push(cmd)
        else:
            self.set_block_positions(after)
        return True

    def delete_selected(self) -> None:
        if not self.selected_blocks():
            return
        if self.undo_stack is not None:
            self.undo_stack.push(DeleteSelectionCommand(self))
        else:
            self.remove_blocks_by_ids({b.block.id for b in self.selected_blocks()})

    def _remove_wire(self, wire: WireItem) -> None:
        self._detach_link_from_switches(wire.wire)
        wire.src.remove_wire(wire)
        wire.dst.remove_wire(wire)
        if wire.scene() is self:
            self.removeItem(wire)

    @staticmethod
    def _id_key(value: str) -> int:
        tail = value.rsplit("-", 1)[-1]
        return int(tail) if tail.isdigit() else 0

    def to_design(self, name: str) -> Design:
        block_items = sorted(self._block_items(), key=lambda it: self._id_key(it.block.id))
        for item in block_items:
            item.sync_position()
        blocks = [item.block for item in block_items]
        wires = [
            w.wire for w in sorted(self._wire_items(), key=lambda w: self._id_key(w.wire.id))
        ]
        return Design(name=name, blocks=blocks, wires=wires)

    def load_design(self, design: Design) -> None:
        """Replace the scene with blocks and wires from a Design (import)."""
        self.restore_design(design)
        self.notify.emit(
            f"Imported \"{design.name}\": {len(design.blocks)} block(s), "
            f"{len(design.wires)} wire(s)."
        )


class SandboxView(QGraphicsView):
    """Scrollable viewport over the Sandbox scene with a dotted grid backdrop."""

    GRID = 26
    ZOOM_STEP = 1.15
    ZOOM_MIN = 0.25
    ZOOM_MAX = 4.0

    def __init__(self, scene: SandboxScene, parent=None) -> None:
        super().__init__(scene, parent)
        self.setRenderHint(QPainter.Antialiasing, True)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setRubberBandSelectionMode(Qt.IntersectsItemShape)
        self.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        # Keep scene (0, 0) fixed through window/dock layout passes.
        self.setResizeAnchor(QGraphicsView.NoAnchor)
        self.setTransformationAnchor(QGraphicsView.NoAnchor)
        self.setFocusPolicy(Qt.StrongFocus)
        self._origin_pinned = False
        self._panning = False
        self._space_down = False
        self._pan_last = None
        self._drag_before_pan: QGraphicsView.DragMode | None = None

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._origin_pinned:
            self._origin_pinned = True
            # Defer until after dock/layout resize so AnchorViewCenter can't win.
            QTimer.singleShot(0, self.scroll_to_origin)

    def scroll_to_origin(self) -> None:
        """Put scene coordinate (0, 0) at the top-left of the viewport."""
        self.horizontalScrollBar().setValue(0)
        self.verticalScrollBar().setValue(0)

    def _current_scale(self) -> float:
        return self.transform().m11()

    def wheelEvent(self, event) -> None:
        if event.angleDelta().y() == 0:
            super().wheelEvent(event)
            return
        factor = self.ZOOM_STEP if event.angleDelta().y() > 0 else 1.0 / self.ZOOM_STEP
        new_scale = self._current_scale() * factor
        if new_scale < self.ZOOM_MIN or new_scale > self.ZOOM_MAX:
            event.accept()
            return
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.scale(factor, factor)
        self.setTransformationAnchor(QGraphicsView.NoAnchor)
        event.accept()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Space and not event.isAutoRepeat():
            self._space_down = True
            if not self._panning:
                self.setCursor(Qt.OpenHandCursor)
            event.accept()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event) -> None:
        if event.key() == Qt.Key_Space and not event.isAutoRepeat():
            self._space_down = False
            if not self._panning:
                self.unsetCursor()
            event.accept()
            return
        super().keyReleaseEvent(event)

    def mousePressEvent(self, event) -> None:
        pan = event.button() == Qt.MiddleButton or (
            event.button() == Qt.LeftButton and self._space_down
        )
        if pan:
            self._panning = True
            self._pan_last = event.position().toPoint()
            self._drag_before_pan = self.dragMode()
            self.setDragMode(QGraphicsView.NoDrag)
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._panning and self._pan_last is not None:
            pos = event.position().toPoint()
            delta = pos - self._pan_last
            self._pan_last = pos
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x()
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y()
            )
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._panning and event.button() in (Qt.LeftButton, Qt.MiddleButton):
            self._panning = False
            self._pan_last = None
            if self._drag_before_pan is not None:
                self.setDragMode(self._drag_before_pan)
                self._drag_before_pan = None
            self.setCursor(Qt.OpenHandCursor if self._space_down else Qt.ArrowCursor)
            if not self._space_down:
                self.unsetCursor()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        painter.fillRect(rect, QColor("#fbfbfc"))
        # Antialiasing + 1px drawPoint vanishes on HiDPI; paint crisp dots instead.
        painter.setRenderHint(QPainter.Antialiasing, False)
        left = int(rect.left()) - (int(rect.left()) % self.GRID)
        top = int(rect.top()) - (int(rect.top()) % self.GRID)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor("#c5c9ce")))
        r = 1.25
        x = left
        while x < rect.right():
            y = top
            while y < rect.bottom():
                painter.drawRect(QRectF(x - r, y - r, r * 2, r * 2))
                y += self.GRID
            x += self.GRID
