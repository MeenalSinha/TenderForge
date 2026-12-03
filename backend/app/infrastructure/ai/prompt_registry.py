"""Versioned Prompt Template Registry."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from backend.app.core.config import settings


@dataclass(frozen=True)
class PromptTemplateRecord:
    name: str
    version_hash: str
    content: str
    path: str


class PromptRegistry:
    """Loads external prompt templates with deterministic SHA-256 versioning."""

    def __init__(self, prompts_dir: Optional[str] = None) -> None:
        self._dir = Path(prompts_dir or settings.PROMPTS_DIR)
        self._cache: Dict[str, PromptTemplateRecord] = {}
        self.reload()

    def reload(self) -> None:
        self._cache.clear()
        if not self._dir.exists():
            return
        for fp in sorted(self._dir.glob("*.txt")):
            content = fp.read_text(encoding="utf-8")
            digest = hashlib.sha256(content.encode("utf-8")).hexdigest()[:12]
            self._cache[fp.stem] = PromptTemplateRecord(
                name=fp.stem,
                version_hash=digest,
                content=content,
                path=str(fp),
            )

    def get_prompt(self, name: str) -> Optional[PromptTemplateRecord]:
        return self._cache.get(name)

    def list_prompts(self) -> List[PromptTemplateRecord]:
        return list(self._cache.values())


prompt_registry = PromptRegistry()
