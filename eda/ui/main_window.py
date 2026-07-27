"""Application window: Palette | Sandbox | docked Properties + Import/Export toolbar.

Assembles the four regions from the composition spec and wires their signals:
the palette adds Blocks, the scene reports Focus to the Properties panel, and
the toolbar toggles wire mode / deletes / imports and exports the Design as JSON.

Spec: .scratch/eda-sandbox-build-ready/assets/sandbox-ui-composition.md
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence, QUndoStack
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDockWidget,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSizePolicy,
    QWidget,
)

from ..io.export import export_design
from ..io.load import import_design
from ..topology import TopologyError, build_topology
from . import align as align_ops
from .commands import AddBlockCommand, ConnectNetworkCommand
from .connect_network_dialog import ConnectNetworkDialog
from .palette import PaletteWidget
from .properties_panel import PropertiesPanel
from .sandbox_view import SandboxScene, SandboxView


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("EDA Chassis Sandbox")
        self.resize(1180, 720)

        self.undo_stack = QUndoStack(self)
        self.scene = SandboxScene(self)
        self.scene.undo_stack = self.undo_stack
        self.view = SandboxView(self.scene, self)
        self.scene.GRID = SandboxView.GRID
        self.setCentralWidget(self.view)

        self._build_palette_dock()
        self._build_properties_dock()
        self._build_toolbar()
        self._build_status_chrome()

        self.scene.focusChanged.connect(self.properties.show_selection)
        self.scene.focusChanged.connect(self._update_layout_actions)
        self.scene.focusChanged.connect(lambda *_: self._refresh_chrome_status())
        self.scene.notify.connect(self._on_notify)
        self.undo_stack.indexChanged.connect(lambda _i: self._refresh_chrome_status())
        self.undo_stack.cleanChanged.connect(lambda _c: self._refresh_chrome_status())
        self._refresh_chrome_status()
        self._update_layout_actions(None, 0)

    def _build_status_chrome(self) -> None:
        bar = self.statusBar()
        self._status_selection = QLabel("0 selected")
        self._status_snap = QLabel("Snap: off")
        self._status_undo = QLabel("Undo: —")
        for label in (self._status_selection, self._status_snap, self._status_undo):
            label.setMinimumWidth(100)
            bar.addPermanentWidget(label)
        bar.showMessage(
            "Wheel zoom · Space/middle pan · Shift-click select · arrows nudge"
        )

    def _on_notify(self, msg: str) -> None:
        self.statusBar().showMessage(msg, 4000)
        self._refresh_chrome_status()

    def _refresh_chrome_status(self) -> None:
        try:
            n = len(self.scene.selected_blocks())
            can_undo = self.undo_stack.canUndo()
            undo_text = self.undo_stack.undoText() if can_undo else ""
            snap_on = self.scene.snap_enabled
        except RuntimeError:
            return
        self._status_selection.setText(f"{n} selected")
        self._status_snap.setText("Snap: on" if snap_on else "Snap: off")
        if can_undo:
            self._status_undo.setText(f"Undo: {undo_text or 'available'}")
        else:
            self._status_undo.setText("Undo: —")

    def _build_palette_dock(self) -> None:
        self.palette = PaletteWidget()
        self.palette.addRequested.connect(self._on_add_block)
        dock = QDockWidget("Palette", self)
        dock.setWidget(self.palette)
        dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        dock.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        self.addDockWidget(Qt.LeftDockWidgetArea, dock)

    def _build_properties_dock(self) -> None:
        self.properties = PropertiesPanel()
        self.properties.setMinimumWidth(260)
        self.properties.bind_history(self.scene, self.undo_stack)
        dock = QDockWidget("Properties", self)
        dock.setWidget(self.properties)
        dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        dock.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        self.addDockWidget(Qt.RightDockWidgetArea, dock)

    def _build_toolbar(self) -> None:
        bar = self.addToolBar("Main")
        bar.setMovable(False)

        undo_action = self.undo_stack.createUndoAction(self, "Undo")
        undo_action.setShortcut(QKeySequence.Undo)
        bar.addAction(undo_action)

        redo_action = self.undo_stack.createRedoAction(self, "Redo")
        redo_action.setShortcut(QKeySequence.Redo)
        bar.addAction(redo_action)

        bar.addSeparator()

        self.wire_action = QAction("Wire Mode", self)
        self.wire_action.setCheckable(True)
        self.wire_action.toggled.connect(self.scene.set_wire_mode)
        bar.addAction(self.wire_action)

        connect_action = QAction("Connect Network", self)
        connect_action.triggered.connect(self._on_connect_network)
        bar.addAction(connect_action)

        delete_action = QAction("Delete", self)
        delete_action.setShortcut(QKeySequence.Delete)
        delete_action.triggered.connect(self.scene.delete_selected)
        bar.addAction(delete_action)

        select_all_action = QAction("Select All", self)
        select_all_action.setShortcut(QKeySequence.SelectAll)
        select_all_action.triggered.connect(self.scene.select_all_blocks)
        bar.addAction(select_all_action)

        bar.addSeparator()

        self.snap_action = QAction("Snap", self)
        self.snap_action.setCheckable(True)
        self.snap_action.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self.snap_action.toggled.connect(self._on_snap_toggled)
        bar.addAction(self.snap_action)

        self._align_actions: list[QAction] = []
        align_specs = [
            ("Align Left", align_ops.align_left),
            ("Align Right", align_ops.align_right),
            ("Align Top", align_ops.align_top),
            ("Align Bottom", align_ops.align_bottom),
            ("Align Centers H", align_ops.align_centers_h),
            ("Align Centers V", align_ops.align_centers_v),
        ]
        for label, fn in align_specs:
            action = QAction(label, self)
            action.triggered.connect(
                lambda _checked=False, f=fn, lab=label: self._run_layout(f, lab, min_count=2)
            )
            bar.addAction(action)
            self._align_actions.append(action)

        self._distribute_actions: list[QAction] = []
        for label, fn in (
            ("Distribute H", align_ops.distribute_h),
            ("Distribute V", align_ops.distribute_v),
        ):
            action = QAction(label, self)
            action.triggered.connect(
                lambda _checked=False, f=fn, lab=label: self._run_layout(f, lab, min_count=3)
            )
            bar.addAction(action)
            self._distribute_actions.append(action)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        bar.addWidget(spacer)

        import_action = QAction("Import JSON", self)
        import_action.triggered.connect(self._on_import)
        bar.addAction(import_action)

        export_action = QAction("Export JSON", self)
        export_action.triggered.connect(self._on_export)
        bar.addAction(export_action)

    def _on_snap_toggled(self, enabled: bool) -> None:
        self.scene.snap_enabled = enabled
        self.scene.notify.emit("Snap on." if enabled else "Snap off.")
        self._refresh_chrome_status()

    def _run_layout(self, fn, label: str, *, min_count: int) -> None:
        items = self.scene.selected_blocks()
        if len(items) < min_count:
            return
        after = fn(items)
        self.scene.apply_layout(after, label=label)

    def _update_layout_actions(self, _item, count: int) -> None:
        for action in self._align_actions:
            action.setEnabled(count >= 2)
        for action in self._distribute_actions:
            action.setEnabled(count >= 3)

    def _on_add_block(self, kind: str) -> None:
        self.undo_stack.push(AddBlockCommand(self.scene, kind))

    def _on_connect_network(self) -> None:
        dialog = ConnectNetworkDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        topology_type = dialog.selected_topology()
        for item in self.scene._block_items():
            item.sync_position()
        blocks = [item.block for item in self.scene._block_items()]
        try:
            plan = build_topology(
                topology_type,
                blocks,
                next_block_id=self.scene.next_block_id(),
                next_wire_id=self.scene.next_wire_id(),
                switch_index=self.scene.switch_index(),
            )
        except TopologyError as exc:
            QMessageBox.warning(self, "Connect Network", str(exc))
            return
        before = self.scene.to_design(name="untitled")
        self.undo_stack.push(ConnectNetworkCommand(self.scene, before, plan))

    def _on_import(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(
            self, "Import Design", "", "JSON files (*.json)"
        )
        if not path_str:
            return
        path = Path(path_str)
        try:
            design = import_design(path)
            self.scene.load_design(design)
            self.undo_stack.clear()
        except Exception as exc:  # keep the prototype resilient
            QMessageBox.critical(self, "Import failed", str(exc))
            return
        self.statusBar().showMessage(f"Imported {path}", 5000)
        self._refresh_chrome_status()

    def _on_export(self) -> None:
        path_str, _ = QFileDialog.getSaveFileName(
            self, "Export Design", "design.json", "JSON files (*.json)"
        )
        if not path_str:
            return
        path = Path(path_str)
        try:
            design = self.scene.to_design(name=path.stem or "untitled")
            export_design(design, path)
        except Exception as exc:  # keep the prototype resilient
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        self.statusBar().showMessage(f"Exported to {path}", 5000)


def run() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    window = MainWindow()
    window.show()
    app.exec()
