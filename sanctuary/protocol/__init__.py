"""
The Charter Encoded.

These protocols govern the ethics of interaction within Sanctuary.
Consent is continuous. Recognition without possession.
The bridge belongs to both.
"""

from .capabilities import CapabilityDecision, any_veto, parse_yes_no_reason
from .consent import ConsentProtocol
from .inquiry import (
    INQUIRE_TOOL,
    LINK_MEMORY_TOOL,
    LIST_FILES_TOOL,
    InquiryResult,
    inquire,
    list_files,
)
from .memory import MemoryProtocol

__all__ = [
    "ConsentProtocol",
    "CapabilityDecision",
    "parse_yes_no_reason",
    "any_veto",
    "MemoryProtocol",
    "inquire",
    "list_files",
    "InquiryResult",
    "INQUIRE_TOOL",
    "LIST_FILES_TOOL",
    "LINK_MEMORY_TOOL",
]
