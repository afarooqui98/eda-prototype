"""Shared Socket sandbox visual: directional chevron + circular pin-dot.

EDA convention notes (why not a plain rectangle):
- Vivado IP Integrator draws bus *interfaces* as square stubs on an IP edge;
  standalone connection terminals in schematics are circles ("pin dots").
- KiCad/EasyEDA: unconnected pin ends are small circles that disappear when wired.
- UML literally names the open semicircle a "socket" (required interface).
- For Initiator→Target flow, a chevron body encodes direction the way
  interconnect block diagrams encode master/slave ports.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen

from .block_item import BlockItem, circle_edge_point

BLOCK_W = 150.0
BLOCK_H = 74.0
# Depth of the chevron tip; keeps the label area readable.
CHEVRON = 22.0
# Schematic-style connection terminal at the active end of the Socket.
PIN_R = 6.0
BADGE = 18.0
BADGE_FILL = QColor(0, 0, 0, 90)
LABEL_COLOR = QColor("#0f1720")
PIN_FILL = QColor("#1b1e22")


class SocketBlockItem(BlockItem):
    """Directional Socket: chevron body + circular pin where wires attach."""

    def __init__(self, block) -> None:
        super().__init__(block, QRectF(0.0, 0.0, BLOCK_W, BLOCK_H))

    def fill_color(self) -> QColor:
        raise NotImplementedError

    def badge_letter(self) -> str:
        raise NotImplementedError

    def points_outward(self) -> bool:
        """True = Initiator (chevron + pin on the right); False = Target (left)."""
        raise NotImplementedError

    def pin_center_local(self) -> QPointF:
        y = BLOCK_H / 2
        if self.points_outward():
            return QPointF(BLOCK_W - PIN_R, y)
        return QPointF(PIN_R, y)

    def edge_point_toward(self, toward: QPointF) -> QPointF:
        """Wires meet the pin-dot, not the bounding-box edge."""
        return circle_edge_point(
            self.mapToScene(self.pin_center_local()), toward, PIN_R
        )

    def shape(self) -> QPainterPath:
        return self._body_path()

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.Antialiasing, True)

        path = self._body_path()
        painter.setPen(self._border_pen())
        painter.setBrush(QBrush(self.fill_color()))
        painter.drawPath(path)

        # Circular pin-dot at the active end (schematic terminal convention).
        pin = self.pin_center_local()
        painter.setBrush(QBrush(PIN_FILL))
        painter.setPen(QPen(PIN_FILL, 1))
        painter.drawEllipse(pin, PIN_R, PIN_R)

        badge_x = 6.0 if self.points_outward() else CHEVRON + 6.0
        badge_rect = QRectF(badge_x, 6, BADGE, BADGE)
        painter.setBrush(QBrush(BADGE_FILL))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(QPen(QColor("white")))
        badge_font = QFont()
        badge_font.setBold(True)
        badge_font.setPointSize(9)
        painter.setFont(badge_font)
        painter.drawText(badge_rect, Qt.AlignCenter, self.badge_letter())

        painter.setPen(QPen(LABEL_COLOR))
        label_font = QFont()
        label_font.setPointSize(10)
        painter.setFont(label_font)
        name = self.block.properties.name
        protocol = getattr(
            self.block.properties.protocol, "value", self.block.properties.protocol
        )
        # Label sits in the flat body, clear of the chevron tip.
        if self.points_outward():
            label_rect = QRectF(0.0, 0.0, BLOCK_W - CHEVRON, BLOCK_H)
        else:
            label_rect = QRectF(CHEVRON, 0.0, BLOCK_W - CHEVRON, BLOCK_H)
        painter.drawText(label_rect, Qt.AlignCenter, f"{name}\n({protocol})")

    def _body_path(self) -> QPainterPath:
        """Chevron / arrow body pointing toward the wire-facing side."""
        w, h, c = BLOCK_W, BLOCK_H, CHEVRON
        path = QPainterPath()
        if self.points_outward():
            # Tip on the right (Initiator drives outward).
            path.moveTo(0.0, 0.0)
            path.lineTo(w - c, 0.0)
            path.lineTo(w, h / 2)
            path.lineTo(w - c, h)
            path.lineTo(0.0, h)
        else:
            # Tip on the left (Target receives).
            path.moveTo(c, 0.0)
            path.lineTo(w, 0.0)
            path.lineTo(w, h)
            path.lineTo(c, h)
            path.lineTo(0.0, h / 2)
        path.closeSubpath()
        return path
