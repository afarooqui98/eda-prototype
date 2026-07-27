"""Switch Block Kind — topology hub; no user-facing Properties."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from .base import BlockBase
from eda.model.schemas.generated.switch_generated import SwitchPropsGenerated

SWITCH_KIND = "Switch"


class SwitchProps(SwitchPropsGenerated):
    """No user-facing Properties; topology links live on SwitchBlock."""


class SwitchBlock(BlockBase):
    kind: Literal["Switch"] = SWITCH_KIND
    properties: SwitchProps = Field(default_factory=SwitchProps)
    links: list[str] = Field(default_factory=list)
