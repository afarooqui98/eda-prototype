"""Block Palette: exactly two entries, InitiatorSocket (blue/I) and
TargetSocket (amber/T). Clicking an entry adds a Block of that Kind to the
Sandbox. Protocol is chosen afterward in the Properties panel.

Spec: .scratch/eda-sandbox-build-ready/assets/sandbox-ui-composition.md
      .scratch/eda-sandbox-build-ready/assets/initiator-target-visuals.md
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from ..model.kinds import INITIATOR_KIND, TARGET_KIND

_STYLE = """
QPushButton {{
    background-color: {fill};
    color: {text};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 14px;
    text-align: left;
    font-weight: 600;
}}
QPushButton:hover {{ border: 2px solid {border}; }}
"""


class PaletteWidget(QWidget):
    """Two-entry palette. Emits `addRequested(kind)` when an entry is clicked."""

    addRequested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        header = QLabel("Palette")
        header.setStyleSheet("font-weight: 600;")
        layout.addWidget(header)

        layout.addWidget(self._button("I   InitiatorSocket", INITIATOR_KIND, "#4a78b0", "#2f5680"))
        layout.addWidget(self._button("T   TargetSocket", TARGET_KIND, "#d99a2b", "#a06f16"))
        layout.addStretch(1)

    def _button(self, label: str, kind: str, fill: str, border: str) -> QPushButton:
        btn = QPushButton(label)
        text = "white" if kind == INITIATOR_KIND else "#3a2a06"
        btn.setStyleSheet(_STYLE.format(fill=fill, text=text, border=border))
        btn.clicked.connect(lambda: self.addRequested.emit(kind))
        return btn
