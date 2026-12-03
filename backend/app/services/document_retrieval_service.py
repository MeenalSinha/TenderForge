"""Tenant-isolated Hybrid Document Retrieval Service."""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import Document, ExtractedContent

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}", re.IGNORECASE)


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall((text or "").lower())


class DocumentRetrievalService:
    """Retrieves relevant document chunks with strict workspace isolation and provenance."""

    def search(
        self,
        db: Session,
        workspace_id: str,
        query: str,
        document_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        query_tokens = _tokenize(query)
        if not query_tokens:
            return []

        q = (
            db.query(ExtractedContent, Document)
            .join(Document, ExtractedContent.document_id == Document.id)
            .filter(Document.workspace_id == workspace_id)
        )
        if document_id:
            q = q.filter(Document.id == document_id)

        rows = q.all()
        if not rows:
            return []

        # Compute IDF over workspace chunks
        num_docs = len(rows)
        doc_freq: Dict[str, int] = {}
        chunk_tokens_list: List[List[str]] = []
        for chunk, _doc in rows:
            tokens = _tokenize(chunk.content)
            chunk_tokens_list.append(tokens)
            unique_tokens = set(tokens)
            for t in query_tokens:
                if t in unique_tokens:
                    doc_freq[t] = doc_freq.get(t, 0) + 1

        scored: List[Dict[str, Any]] = []
        query_lower = query.strip().lower()
        for (chunk, doc), tokens in zip(rows, chunk_tokens_list, strict=False):
            if not tokens:
                continue
            tf_map: Dict[str, int] = {}
            for t in tokens:
                tf_map[t] = tf_map.get(t, 0) + 1

            score = 0.0
            for qt in query_tokens:
                tf = tf_map.get(qt, 0)
                if tf > 0:
                    idf = math.log((num_docs + 1) / (doc_freq.get(qt, 0) + 1)) + 1.0
                    score += (1 + math.log(tf)) * idf

            if query_lower in chunk.content.lower():
                score += 2.0

            if score > 0:
                scored.append(
                    {
                        "chunk_id": chunk.id,
                        "document_id": doc.id,
                        "document_filename": doc.original_filename,
                        "document_version": doc.current_version,
                        "chunk_index": chunk.chunk_index,
                        "page_number": chunk.page_number,
                        "start_char": chunk.start_char,
                        "end_char": chunk.end_char,
                        "section_title": chunk.section_title,
                        "block_type": chunk.block_type,
                        "content": chunk.content,
                        "score": round(score, 4),
                        "citation": f"{doc.original_filename} (v{doc.current_version}, p.{chunk.page_number or 1})",
                    }
                )

        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:limit]
