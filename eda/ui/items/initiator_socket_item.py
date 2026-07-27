"""InitiatorSocket sandbox item."""

from __future__ import annotations

from PySide6.QtGui import QColor

from .socket_item import SocketBlockItem

INITIATOR_FILL = QColor("#4a78b0")


class InitiatorSocketItem(SocketBlockItem):
    def fill_color(self) -> QColor:
        return INITIATOR_FILL

    def badge_letter(self) -> str:
        return "I"

    def points_outward(self) -> bool:
        return True
