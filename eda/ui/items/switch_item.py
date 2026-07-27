"""Switch sandbox item: circle with X."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QBrush, QColor, QPainter, QPen

from .block_item import BORDER, BlockItem, circle_edge_point

SWITCH_SIZE = 48.0
SWITCH_FILL = QColor("#e8eaed")


class SwitchItem(BlockItem):
    def __init__(self, block) -> None:
        super().__init__(block, QRectF(0.0, 0.0, SWITCH_SIZE, SWITCH_SIZE))

    def edge_point_toward(self, toward: QPointF) -> QPointF:
        return circle_edge_point(self.center_scene(), toward, SWITCH_SIZE / 2)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(self._border_pen())
        painter.setBrush(QBrush(SWITCH_FILL))
        painter.drawEllipse(self._rect)
        inset = 12.0
        r = self._rect.adjusted(inset, inset, -inset, -inset)
        painter.setPen(QPen(BORDER, 2))
        painter.drawLine(r.topLeft(), r.bottomRight())
        painter.drawLine(r.topRight(), r.bottomLeft())
