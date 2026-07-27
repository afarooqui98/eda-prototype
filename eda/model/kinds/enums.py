"""Shared named enum Property vocabulary for Block kinds.

Add new hardware-facing enums here; Kind JSON schemas reference them by
lowercase type key (e.g. ``"type": "protocol"`` → ``Protocol``).
"""

from __future__ import annotations

from enum import Enum


class Protocol(str, Enum):
    AXI = "AXI"
    AHB = "AHB"
    APB = "APB"
