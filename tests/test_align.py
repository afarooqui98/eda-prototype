"""Align / distribute layout helpers (no Qt app required)."""

from __future__ import annotations

from eda.ui import align as align_ops


class _Pos:
    def __init__(self, x: float, y: float) -> None:
        self._x, self._y = x, y

    def x(self) -> float:
        return self._x

    def y(self) -> float:
        return self._y


class _Rect:
    def __init__(self, w: float, h: float) -> None:
        self._w, self._h = w, h

    def width(self) -> float:
        return self._w

    def height(self) -> float:
        return self._h


class _Block:
    def __init__(self, id: str) -> None:
        self.id = id


class _Item:
    def __init__(self, id: str, x: float, y: float, w: float = 10.0, h: float = 10.0) -> None:
        self.block = _Block(id)
        self._rect = _Rect(w, h)
        self._pos = _Pos(x, y)

    def pos(self) -> _Pos:
        return self._pos


def test_align_left():
    items = [_Item("a", 40, 0), _Item("b", 10, 20)]
    out = align_ops.align_left(items)
    assert out["a"] == (10.0, 0.0)
    assert out["b"] == (10.0, 20.0)


def test_distribute_h_extremes_fixed():
    items = [_Item("a", 0, 0), _Item("b", 40, 0), _Item("c", 90, 0)]
    out = align_ops.distribute_h(items)
    assert out["a"][0] == 0.0
    assert out["c"][0] == 90.0
    assert out["b"][0] == 45.0
