"""Dialog to choose a network topology type before Connect Network runs."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QVBoxLayout,
)

from ..topology import TopologyType

_TOPOLOGY_LABELS: dict[TopologyType, str] = {
    TopologyType.STAR: "Star (single switch)",
    TopologyType.CROSSBAR: "Crossbar (full mesh)",
}


class ConnectNetworkDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Connect Network")
        self.setModal(True)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self._combo = QComboBox()
        for topo, label in _TOPOLOGY_LABELS.items():
            self._combo.addItem(label, topo)
        form.addRow("Topology", self._combo)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def selected_topology(self) -> TopologyType:
        return self._combo.currentData()
