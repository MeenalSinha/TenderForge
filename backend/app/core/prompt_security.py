"""Prompt-injection defenses for untrusted tender documents."""

from __future__ import annotations

import re
from typing import Any, Dict, List

_INJECTION_PATTERNS = [
    ("ignore_instructions", re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE)),
    ("system_prompt_probe", re.compile(r"(reveal|print|show|output)\s+(the\s+)?(system\s+prompt|secrets?|api[_\s]?key)", re.IGNORECASE)),
    ("role_override", re.compile(r"(you\s+are\s+now|act\s+as\s+admin|override\s+role|bypass\s+rbac)", re.IGNORECASE)),
    ("tool_hijack", re.compile(r"(call_tool|execute_tool|run_command|<\s*/?\s*system\s*>)", re.IGNORECASE)),
]


def detect_prompt_injection(text: str) -> Dict[str, Any]:
    """Inspect untrusted document text for prompt-injection patterns."""
    if not text:
        return {"flagged": False, "matches": []}

    matches: List[str] = []
    for label, pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            matches.append(label)

    return {"flagged": len(matches) > 0, "matches": matches}


def wrap_untrusted_document(text: str, document_id: str) -> str:
    """Wrap untrusted document content in escaped delimiters so it cannot break prompt boundaries."""
    sanitized = (
        (text or "")
        .replace("<untrusted_document_content", "&lt;untrusted_document_content")
        .replace("</untrusted_document_content>", "&lt;/untrusted_document_content&gt;")
    )
    return (
        f'<untrusted_document_content document_id="{document_id}">\n'
        f"{sanitized}\n"
        f"</untrusted_document_content>"
    )
