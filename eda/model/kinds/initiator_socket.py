"""InitiatorSocket Block Kind and its Properties."""

from __future__ import annotations

from typing import Literal

from .base import BlockBase
from eda.model.schemas.generated.initiator_socket_generated import (
    InitiatorPropsGenerated,
)

INITIATOR_KIND = "InitiatorSocket"


class InitiatorProps(InitiatorPropsGenerated):
    pass


class InitiatorSocketBlock(BlockBase):
    kind: Literal["InitiatorSocket"] = INITIATOR_KIND
    properties: InitiatorProps
