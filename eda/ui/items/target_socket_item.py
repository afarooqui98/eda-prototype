"""TargetSocket sandbox item."""

from __future__ import annotations

from PySide6.QtGui import QColor

from .socket_item import SocketBlockItem

TARGET_FILL = QColor("#d99a2b")


class TargetSocketItem(SocketBlockItem):
    def fill_color(self) -> QColor:
        return TARGET_FILL

    def badge_letter(self) -> str:
        return "T"

    def points_outward(self) -> bool:
        return False
