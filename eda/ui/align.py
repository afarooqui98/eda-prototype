"""Selection layout: align and distribute Block positions (top-left coords)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from .items.block_item import BlockItem


def _box(item: BlockItem) -> tuple[float, float, float, float]:
    """Return (left, top, right, bottom) in scene coords for the Block body."""
    x = float(item.pos().x())
    y = float(item.pos().y())
    w = float(item._rect.width())
    h = float(item._rect.height())
    return x, y, x + w, y + h


def _union(items: list[BlockItem]) -> tuple[float, float, float, float]:
    boxes = [_box(it) for it in items]
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def _positions(
    items: list[BlockItem],
    place: Callable[[BlockItem, tuple[float, float, float, float]], tuple[float, float]],
) -> dict[str, tuple[float, float]]:
    union = _union(items)
    return {it.block.id: place(it, union) for it in items}


def align_left(items: list[BlockItem]) -> dict[str, tuple[float, float]]:
    def place(it: BlockItem, union: tuple[float, float, float, float]) -> tuple[float, float]:
        _l, t, _r, _b = _box(it)
        return union[0], t

    return _positions(items, place)


def align_right(items: list[BlockItem]) -> dict[str, tuple[float, float]]:
    def place(it: BlockItem, union: tuple[float, float, float, float]) -> tuple[float, float]:
        _l, t, _r, _b = _box(it)
        w = float(it._rect.width())
        return union[2] - w, t

    return _positions(items, place)


def align_top(items: list[BlockItem]) -> dict[str, tuple[float, float]]:
    def place(it: BlockItem, union: tuple[float, float, float, float]) -> tuple[float, float]:
        l, _t, _r, _b = _box(it)
        return l, union[1]

    return _positions(items, place)


def align_bottom(items: list[BlockItem]) -> dict[str, tuple[float, float]]:
    def place(it: BlockItem, union: tuple[float, float, float, float]) -> tuple[float, float]:
        l, _t, _r, _b = _box(it)
        h = float(it._rect.height())
        return l, union[3] - h

    return _positions(items, place)


def align_centers_h(items: list[BlockItem]) -> dict[str, tuple[float, float]]:
    def place(it: BlockItem, union: tuple[float, float, float, float]) -> tuple[float, float]:
        _l, t, _r, _b = _box(it)
        w = float(it._rect.width())
        cx = (union[0] + union[2]) / 2.0
        return cx - w / 2.0, t

    return _positions(items, place)


def align_centers_v(items: list[BlockItem]) -> dict[str, tuple[float, float]]:
    def place(it: BlockItem, union: tuple[float, float, float, float]) -> tuple[float, float]:
        l, _t, _r, _b = _box(it)
        h = float(it._rect.height())
        cy = (union[1] + union[3]) / 2.0
        return l, cy - h / 2.0

    return _positions(items, place)


def distribute_h(items: list[BlockItem]) -> dict[str, tuple[float, float]]:
    ordered = sorted(items, key=lambda it: _box(it)[0] + float(it._rect.width()) / 2.0)
    n = len(ordered)
    c0 = _box(ordered[0])[0] + float(ordered[0]._rect.width()) / 2.0
    c1 = _box(ordered[-1])[0] + float(ordered[-1]._rect.width()) / 2.0
    out: dict[str, tuple[float, float]] = {}
    for i, it in enumerate(ordered):
        t = i / (n - 1)
        cx = c0 + t * (c1 - c0)
        _l, top, _r, _b = _box(it)
        out[it.block.id] = (cx - float(it._rect.width()) / 2.0, top)
    return out


def distribute_v(items: list[BlockItem]) -> dict[str, tuple[float, float]]:
    ordered = sorted(items, key=lambda it: _box(it)[1] + float(it._rect.height()) / 2.0)
    n = len(ordered)
    c0 = _box(ordered[0])[1] + float(ordered[0]._rect.height()) / 2.0
    c1 = _box(ordered[-1])[1] + float(ordered[-1]._rect.height()) / 2.0
    out: dict[str, tuple[float, float]] = {}
    for i, it in enumerate(ordered):
        t = i / (n - 1)
        cy = c0 + t * (c1 - c0)
        left, _t, _r, _b = _box(it)
        out[it.block.id] = (left, cy - float(it._rect.height()) / 2.0)
    return out
