from __future__ import annotations

import math
import re
from collections import Counter
from sqlalchemy.orm import Session

from app.models import DocumentChunk

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "were", "have", "what",
    "into", "about", "there", "their", "been", "they", "will", "would", "could",
    "should", "which", "where", "when", "than", "then", "also", "over", "under",
    "month", "quarter", "major", "issues", "show", "give", "tell",
}


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]{2,}", text.lower())
    return [t for t in tokens if t not in STOPWORDS]


def search_operational_documents(
    db: Session,
    query: str,
    period: str | None = None,
    site: str | None = None,
    top_k: int = 3,
) -> list[dict]:
    """Lightweight deterministic TF-IDF cosine retrieval over ingested PDFs & engineering notes."""
    q = db.query(DocumentChunk)
    if site and site != "All Sites":
        q = q.filter(DocumentChunk.site.in_([site, "All Sites"]))
    chunks = q.all()
    if not chunks:
        return []

    docs_tokens = [_tokenize(f"{c.source_name} {c.site} {c.doc_type} {c.content}") for c in chunks]
    query_tokens = _tokenize(query)
    if not query_tokens:
        # Fallback to most recent matching period
        filtered = [c for c in chunks if not period or c.period == period][:top_k]
        return [
            {
                "id": c.id,
                "source_name": c.source_name,
                "period": c.period,
                "site": c.site,
                "doc_type": c.doc_type,
                "score": 0.5,
                "excerpt": c.content,
            }
            for c in filtered
        ]

    n_docs = len(docs_tokens)
    df = Counter()
    for toks in docs_tokens:
        for t in set(toks):
            df[t] += 1

    def idf(term: str) -> float:
        return math.log((n_docs + 1) / (df.get(term, 0) + 1)) + 1.0

    q_tf = Counter(query_tokens)
    q_vec = {t: (cnt / len(query_tokens)) * idf(t) for t, cnt in q_tf.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    scored = []
    for chunk, toks in zip(chunks, docs_tokens):
        if not toks:
            continue
        d_tf = Counter(toks)
        d_vec = {t: (cnt / len(toks)) * idf(t) for t, cnt in d_tf.items()}
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        dot = sum(q_vec.get(t, 0.0) * d_vec.get(t, 0.0) for t in q_vec)
        score = dot / (q_norm * d_norm)
        if period and chunk.period == period:
            score += 0.12
        scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for score, c in scored[:top_k]:
        if score <= 0.01 and results:
            continue
        results.append(
            {
                "id": c.id,
                "source_name": c.source_name,
                "period": c.period,
                "site": c.site,
                "doc_type": c.doc_type,
                "score": round(float(score), 3),
                "excerpt": c.content,
            }
        )
    return results
