"""Per-Kind sandbox items and factory."""

from __future__ import annotations

from ...model.kinds import INITIATOR_KIND, SWITCH_KIND, TARGET_KIND
from .block_item import BlockItem
from .initiator_socket_item import InitiatorSocketItem
from .socket_item import BLOCK_H, BLOCK_W, SocketBlockItem
from .switch_item import SWITCH_SIZE, SwitchItem
from .target_socket_item import TargetSocketItem

_KIND_ITEMS = {
    INITIATOR_KIND: InitiatorSocketItem,
    TARGET_KIND: TargetSocketItem,
    SWITCH_KIND: SwitchItem,
}


def make_block_item(block) -> BlockItem:
    """Build the Qt item class for a placed Block."""
    try:
        cls = _KIND_ITEMS[block.kind]
    except KeyError:
        raise ValueError(f"unknown kind: {block.kind!r}") from None
    return cls(block)


__all__ = [
    "BLOCK_H",
    "BLOCK_W",
    "SWITCH_SIZE",
    "BlockItem",
    "InitiatorSocketItem",
    "SocketBlockItem",
    "SwitchItem",
    "TargetSocketItem",
    "make_block_item",
]
