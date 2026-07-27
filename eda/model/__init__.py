"""Typed domain model (Pydantic). No Qt imports belong in this package."""

from .kinds import (
    INITIATOR_KIND,
    SWITCH_KIND,
    TARGET_KIND,
    Block,
    InitiatorProps,
    InitiatorSocketBlock,
    Protocol,
    SwitchBlock,
    SwitchProps,
    TargetProps,
    TargetSocketBlock,
)
from .design import Design, Wire
from .defaults import default_name, make_default_block

__all__ = [
    "INITIATOR_KIND",
    "SWITCH_KIND",
    "TARGET_KIND",
    "Block",
    "InitiatorProps",
    "InitiatorSocketBlock",
    "Protocol",
    "SwitchBlock",
    "SwitchProps",
    "TargetProps",
    "TargetSocketBlock",
    "Design",
    "Wire",
    "default_name",
    "make_default_block",
]
