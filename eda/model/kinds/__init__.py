"""Block Kinds and their Properties.

Two Socket Kinds distinguished by role, plus Switch for connect-network.
`protocol` is a shared enum Property on both sockets (not a Kind discriminator)
and does not constrain wiring in the prototype.
Spec: .scratch/eda-sandbox-build-ready/assets/dummy-block-kinds.md
"""

from __future__ import annotations

from typing import Annotated, Union

from pydantic import Field

from .base import BlockBase, PropsBase, prop
from .initiator_socket import INITIATOR_KIND, InitiatorProps, InitiatorSocketBlock
from .enums import Protocol
from .switch import SWITCH_KIND, SwitchBlock, SwitchProps
from .target_socket import TARGET_KIND, TargetProps, TargetSocketBlock

Block = Annotated[
    Union[InitiatorSocketBlock, TargetSocketBlock, SwitchBlock],
    Field(discriminator="kind"),
]

__all__ = [
    "INITIATOR_KIND",
    "SWITCH_KIND",
    "TARGET_KIND",
    "Block",
    "BlockBase",
    "InitiatorProps",
    "InitiatorSocketBlock",
    "PropsBase",
    "Protocol",
    "SwitchBlock",
    "SwitchProps",
    "TargetProps",
    "TargetSocketBlock",
    "prop",
]
