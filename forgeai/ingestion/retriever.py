"""Hybrid BM25 + TF-IDF retriever with exact-code boosting and non-inflating scoring."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from forgeai.ingestion.chunker import DocumentChunk, chunk_documents
from forgeai.ingestion.loader import LoadedDocument
from forgeai.schemas.models import RetrievalConfig


@dataclass
class RetrievedChunk:
    chunk: DocumentChunk
    score: float
    bm25_score: float
    tfidf_score: float


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9][a-z0-9._-]*", text.lower())


def _extract_code_tokens(query: str) -> list[str]:
    """Extract likely SKUs, policy IDs, or multi-digit codes for exact boost."""
    codes = re.findall(r"\b[A-Z]{1,5}[-_ ]?\d{2,6}[A-Z0-9-]*\b|\b\d{3,6}\b", query)
    return [c.lower() for c in codes]


class HybridRetriever:
    """Combines Okapi BM25 lexical matching with TF-IDF n-gram cosine similarity."""

    def __init__(self, chunks: list[DocumentChunk], config: RetrievalConfig) -> None:
        self.chunks = chunks
        self.config = config
        self._tokenized_corpus = [_tokenize(f"{c.source_file} {c.section_label} {c.text}") for c in chunks]
        self._bm25 = BM25Okapi(self._tokenized_corpus) if chunks else None

        if chunks:
            corpus_texts = [f"{c.source_file} {c.section_label}\n{c.text}" for c in chunks]
            self._vectorizer = TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                max_features=20000,
                sublinear_tf=True,
            )
            self._tfidf_matrix = self._vectorizer.fit_transform(corpus_texts)
        else:
            self._vectorizer = None
            self._tfidf_matrix = None

    @classmethod
    def from_documents(cls, docs: list[LoadedDocument], config: RetrievalConfig) -> "HybridRetriever":
        chunks = chunk_documents(docs, config)
        return cls(chunks=chunks, config=config)

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        score_threshold: Optional[float] = None,
        source_filter: Optional[str] = None,
    ) -> list[RetrievedChunk]:
        if not self.chunks or self._bm25 is None or self._vectorizer is None:
            return []

        k = top_k if top_k is not None else self.config.top_k
        thresh = score_threshold if score_threshold is not None else self.config.score_threshold
        alpha = max(0.0, min(1.0, self.config.hybrid_alpha))

        expanded_query = query
        if self.config.query_expansion:
            # Lightweight morphological & identifier expansion
            tokens = _tokenize(query)
            stems = [t.rstrip("s") for t in tokens if len(t) > 4 and t.endswith("s")]
            if stems:
                expanded_query = f"{query} {' '.join(stems)}"

        q_tokens = _tokenize(expanded_query)
        if not q_tokens:
            return []

        raw_bm25 = np.array(self._bm25.get_scores(q_tokens), dtype=float)
        # Saturating normalization preserves zero/near-zero scores for out-of-scope queries
        raw_bm25 = np.maximum(raw_bm25, 0.0)
        bm25_norm = raw_bm25 / (raw_bm25 + 6.0)

        q_vec = self._vectorizer.transform([expanded_query])
        tfidf_scores = cosine_similarity(q_vec, self._tfidf_matrix).ravel()

        code_tokens = _extract_code_tokens(query)

        results: list[RetrievedChunk] = []
        for idx, chunk in enumerate(self.chunks):
            if source_filter and source_filter.lower() not in chunk.source_file.lower():
                continue
            b_score = float(bm25_norm[idx])
            t_score = float(tfidf_scores[idx])
            combined = (1.0 - alpha) * b_score + alpha * t_score

            if code_tokens:
                lower_text = chunk.text.lower()
                if any(code in lower_text for code in code_tokens):
                    combined += 0.18

            if combined >= thresh:
                results.append(
                    RetrievedChunk(
                        chunk=chunk,
                        score=round(combined, 4),
                        bm25_score=round(b_score, 4),
                        tfidf_score=round(t_score, 4),
                    )
                )

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:k]
