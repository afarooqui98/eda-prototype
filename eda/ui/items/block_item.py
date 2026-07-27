"""Shared sandbox BlockItem: move, focus border, wire bookkeeping, edge hooks."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import QGraphicsItem

BORDER = QColor("#3a3f45")
FOCUS_BORDER = QColor("#1b1e22")
PENDING_BORDER = QColor("#e2483d")


class BlockItem(QGraphicsItem):
    """Base for placed Blocks: position sync, selection, and wire attachment."""

    def __init__(self, block, rect: QRectF) -> None:
        super().__init__()
        self.block = block
        self._rect = rect
        self._wires: list = []
        self._pending = False
        self.setFlags(
            QGraphicsItem.ItemIsMovable
            | QGraphicsItem.ItemIsSelectable
            | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setPos(block.x, block.y)

    @property
    def role(self) -> str:
        return self.block.kind

    def boundingRect(self) -> QRectF:
        return self._rect.adjusted(-2, -2, 2, 2)

    def center_scene(self) -> QPointF:
        return self.mapToScene(self._rect.center())

    def edge_point_toward(self, toward: QPointF) -> QPointF:
        """Scene point on this item's boundary facing `toward`."""
        center = self.center_scene()
        half_w = self._rect.width() / 2
        half_h = self._rect.height() / 2
        dx = toward.x() - center.x()
        dy = toward.y() - center.y()
        if dx == 0 and dy == 0:
            return QPointF(center)
        scales = []
        if dx != 0:
            scales.append(half_w / abs(dx))
        if dy != 0:
            scales.append(half_h / abs(dy))
        s = min(scales)
        return QPointF(center.x() + dx * s, center.y() + dy * s)

    def add_wire(self, wire) -> None:
        self._wires.append(wire)

    def remove_wire(self, wire) -> None:
        if wire in self._wires:
            self._wires.remove(wire)

    def wires(self) -> list:
        return list(self._wires)

    def set_pending(self, pending: bool) -> None:
        self._pending = pending
        self.update()

    def sync_position(self) -> None:
        self.block.x = float(self.pos().x())
        self.block.y = float(self.pos().y())

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange:
            scene = self.scene()
            if (
                scene is not None
                and getattr(scene, "snap_enabled", False)
                and not getattr(scene, "_applying_positions", False)
            ):
                g = float(getattr(scene, "GRID", 26))
                return QPointF(round(value.x() / g) * g, round(value.y() / g) * g)
        if change == QGraphicsItem.ItemPositionHasChanged:
            for wire in self._wires:
                wire.refresh()
        return super().itemChange(change, value)

    def _border_pen(self) -> QPen:
        if self._pending:
            return QPen(PENDING_BORDER, 3, Qt.DashLine)
        if self.isSelected():
            return QPen(FOCUS_BORDER, 3)
        return QPen(BORDER, 1)


def circle_edge_point(center: QPointF, toward: QPointF, radius: float) -> QPointF:
    """Point on the circle boundary facing `toward`."""
    dx = toward.x() - center.x()
    dy = toward.y() - center.y()
    length = math.hypot(dx, dy)
    if length == 0:
        return QPointF(center)
    return QPointF(center.x() + dx / length * radius, center.y() + dy / length * radius)
