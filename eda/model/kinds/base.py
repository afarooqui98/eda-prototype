"""Shared Block and Properties bases.

`prop()` records uservisible / usersettable for the Properties panel.
System-owned data like Switch `links` stays on the Block, not Props.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


def prop(
    *,
    uservisible: bool = True,
    usersettable: bool = True,
    **kwargs: Any,
) -> Any:
    """Field factory that records Property visibility and settability."""
    extra = dict(kwargs.pop("json_schema_extra", None) or {})
    extra["uservisible"] = uservisible
    extra["usersettable"] = usersettable
    return Field(**kwargs, json_schema_extra=extra)


class PropsBase(BaseModel):
    """Base for Kind-specific Property bags."""

    model_config = ConfigDict(validate_assignment=True)


class BlockBase(BaseModel):
    """Shared identity and placement for every placed Block."""

    model_config = ConfigDict(validate_assignment=True)

    id: str
    kind: str
    x: float = 0.0
    y: float = 0.0
