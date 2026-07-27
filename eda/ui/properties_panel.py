"""Docked Properties panel: type-driven editors for the focused Block.

Editors follow the Property type (string -> line edit, enum -> dropdown,
bool -> checkbox, number -> numeric-only line edit). Blank when nothing is
focused; summary when multi-Selection. Edits write into the Block's Pydantic
properties model when Focus is exactly one Block.

Honors uservisible / usersettable from prop() schema extras, and min/max
via Pydantic field constraints plus Qt validators.
"""
from __future__ import annotations

from enum import Enum

from pydantic import ValidationError
from pydantic.fields import FieldInfo
from PySide6.QtCore import Signal
from PySide6.QtGui import QDoubleValidator, QIntValidator
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)


def _schema_extra(field: FieldInfo) -> dict:
    extra = field.json_schema_extra or {}
    return extra if isinstance(extra, dict) else {}


def _numeric_bounds(field: FieldInfo) -> tuple[float | None, float | None]:
    """Return (min, max) from Pydantic ge/le metadata on the field."""
    lo: float | None = None
    hi: float | None = None
    for m in field.metadata:
        ge = getattr(m, "ge", None)
        le = getattr(m, "le", None)
        if ge is not None:
            lo = float(ge)
        if le is not None:
            hi = float(le)
    return lo, hi


class PropertiesPanel(QWidget):
    """Shows and edits Properties when Focus is a single Block; otherwise summary."""

    blockMutated = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._item = None
        self._scene = None
        self.undo_stack = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)
        self._title = QLabel("Properties")
        self._title.setStyleSheet("font-weight: 600;")
        outer.addWidget(self._title)

        self._form_host = QWidget()
        self._form = QFormLayout(self._form_host)
        self._form.setContentsMargins(0, 6, 0, 0)
        outer.addWidget(self._form_host)
        outer.addStretch(1)

        self.show_selection(None, 0)

    def bind_history(self, scene, undo_stack) -> None:
        self._scene = scene
        self.undo_stack = undo_stack

    def show_selection(self, item, count: int) -> None:
        """Update panel for Selection: Focus editors only when count == 1."""
        self._item = item if count == 1 else None
        self._clear_form()

        if count == 0:
            self._title.setText("Properties")
            self._form.addRow(QLabel("No block in focus."))
            return

        if count > 1:
            self._title.setText("Properties")
            self._form.addRow(QLabel(f"{count} selected"))
            return

        assert item is not None
        props = item.block.properties
        name = getattr(props, "name", None)
        if name:
            self._title.setText(f"{name} — {item.block.kind}")
        else:
            self._title.setText(f"{item.block.kind} ({item.block.id})")

        for field_name, field in props.model_fields.items():
            extra = _schema_extra(field)
            if extra.get("uservisible", True) is False:
                continue
            settable = extra.get("usersettable", True) is not False
            editor = self._make_editor(
                props, field_name, field.annotation, field, settable=settable
            )
            self._form.addRow(field_name, editor)

    def show_block(self, item) -> None:
        """Backward-compatible single-item update (count inferred)."""
        self.show_selection(item, 0 if item is None else 1)

    def _clear_form(self) -> None:
        while self._form.rowCount():
            self._form.removeRow(0)

    def _make_editor(
        self,
        props,
        name: str,
        annotation,
        field: FieldInfo,
        *,
        settable: bool,
    ) -> QWidget:
        value = getattr(props, name)

        if annotation is bool:
            box = QCheckBox()
            box.setChecked(bool(value))
            if settable:
                box.toggled.connect(lambda checked, n=name: self._set(n, checked))
            else:
                box.setEnabled(False)
            return box

        if isinstance(annotation, type) and issubclass(annotation, Enum):
            combo = QComboBox()
            members = list(annotation)
            for member in members:
                combo.addItem(member.value, member)
            combo.setCurrentIndex(members.index(value))
            if settable:
                combo.currentIndexChanged.connect(
                    lambda idx, c=combo, n=name: self._set(n, c.itemData(idx))
                )
            else:
                combo.setEnabled(False)
            return combo

        if annotation in (int, float):
            edit = QLineEdit(str(value))
            lo, hi = _numeric_bounds(field)
            if annotation is int:
                validator = QIntValidator()
                if lo is not None:
                    validator.setBottom(int(lo))
                if hi is not None:
                    validator.setTop(int(hi))
            else:
                validator = QDoubleValidator()
                if lo is not None:
                    validator.setBottom(lo)
                if hi is not None:
                    validator.setTop(hi)
            edit.setValidator(validator)
            if settable:
                parse = self._parse_int if annotation is int else self._parse_number
                edit.editingFinished.connect(
                    lambda e=edit, n=name, p=parse: self._set_numeric(n, e, p)
                )
            else:
                edit.setReadOnly(True)
            return edit

        # string (name, base_address, ...)
        edit = QLineEdit("" if value is None else str(value))
        if settable:
            edit.editingFinished.connect(lambda e=edit, n=name: self._set(n, e.text()))
        else:
            edit.setReadOnly(True)
        return edit

    @staticmethod
    def _parse_number(text: str) -> float:
        try:
            return float(text)
        except ValueError:
            return 0.0

    @staticmethod
    def _parse_int(text: str) -> int:
        try:
            return int(float(text))
        except ValueError:
            return 0

    def _set_numeric(self, name: str, edit: QLineEdit, parse) -> None:
        if self._item is None:
            return
        try:
            self._set(name, parse(edit.text()))
        except ValidationError:
            edit.setText(str(getattr(self._item.block.properties, name)))

    def _set(self, name: str, value) -> None:
        if self._item is None:
            return
        old = getattr(self._item.block.properties, name)
        if old == value:
            return
        if self.undo_stack is not None and self._scene is not None:
            from .commands import SetPropertyCommand

            self.undo_stack.push(
                SetPropertyCommand(
                    self._scene, self._item.block.id, name, old, value
                )
            )
        else:
            try:
                setattr(self._item.block.properties, name, value)
            except ValidationError:
                return
            self._item.update()
        if name == "name" and self._item is not None:
            self._title.setText(
                f"{self._item.block.properties.name} — {self._item.block.kind}"
            )
        self.blockMutated.emit()
