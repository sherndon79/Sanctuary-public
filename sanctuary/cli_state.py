from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CliState:
    streaming_enabled: bool = True
    non_interactive: bool = False
    safe_mode: bool = False
    operator_consented: bool = False
