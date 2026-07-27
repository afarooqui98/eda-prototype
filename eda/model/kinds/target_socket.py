"""TargetSocket Block Kind and its Properties."""

from __future__ import annotations

from typing import Literal

from .base import BlockBase
from eda.model.schemas.generated.target_socket_generated import TargetPropsGenerated

TARGET_KIND = "TargetSocket"


class TargetProps(TargetPropsGenerated):
    pass


class TargetSocketBlock(BlockBase):
    kind: Literal["TargetSocket"] = TARGET_KIND
    properties: TargetProps
