"""AUTO-GENERATED — do not edit by hand.

Regenerate with: python -m eda.model.generate_props
Source: eda/model/schemas/initiator_socket.json
"""

from __future__ import annotations

from eda.model.kinds.base import PropsBase, prop
from eda.model.kinds.enums import Protocol


class InitiatorPropsGenerated(PropsBase):
    name: str = prop(uservisible=True, usersettable=True, default='')
    protocol: Protocol = prop(uservisible=True, usersettable=True, default=Protocol.AXI)
    data_width_bits: float = prop(uservisible=True, usersettable=True, default=0.0, ge=0)
    enabled: bool = prop(uservisible=True, usersettable=True, default=False)
