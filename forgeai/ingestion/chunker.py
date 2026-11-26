"""Configurable document chunking preserving section/page provenance and CSV rows."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from forgeai.ingestion.loader import LoadedDocument
from forgeai.schemas.models import RetrievalConfig


@dataclass
class DocumentChunk:
    chunk_id: str
    source_file: str
    section_label: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _chunk_text_blocks(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
    strategy: str,
) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    if strategy == "fixed_chars":
        step = max(80, chunk_size - chunk_overlap)
        chunks: list[str] = []
        for start in range(0, len(text), step):
            piece = text[start : start + chunk_size].strip()
            if piece:
                chunks.append(piece)
            if start + chunk_size >= len(text):
                break
        return chunks

    if strategy == "sentence":
        units = _split_sentences(text)
    else:
        # paragraph-aware: split on blank lines, sub-split oversized paragraphs by sentences
        raw_paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        units = []
        for p in raw_paras:
            if len(p) <= chunk_size:
                units.append(p)
            else:
                units.extend(_split_sentences(p))

    chunks = []
    current = ""
    for unit in units:
        if len(unit) > chunk_size:
            if current:
                chunks.append(current.strip())
                current = ""
            # Hard split oversized single unit
            step = max(80, chunk_size - chunk_overlap)
            for s in range(0, len(unit), step):
                chunks.append(unit[s : s + chunk_size].strip())
            continue

        candidate = f"{current}\n\n{unit}".strip() if current else unit
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current.strip())
            # Word-boundary-safe overlap carry-over from tail of previous chunk
            raw_tail = current[-chunk_overlap:].strip() if chunk_overlap > 0 and current else ""
            if raw_tail and len(current) > chunk_overlap and not current[-chunk_overlap - 1].isspace():
                raw_tail = re.sub(r"^\S+\s+", "", raw_tail)
            tail = raw_tail.strip()
            if tail and len(tail) + len(unit) + 2 <= chunk_size:
                current = f"{tail}\n{unit}".strip()
            else:
                current = unit

    if current.strip():
        chunks.append(current.strip())
    return chunks


def _chunk_csv_document(doc: LoadedDocument, group_size: int) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []
    if doc.dataframe is None or doc.dataframe.empty:
        return chunks

    cols = [str(c) for c in doc.dataframe.columns]
    header = f"CSV File: {doc.meta.filename} | Columns: {', '.join(cols)}"
    rows_text: list[str] = []
    for idx, row in doc.dataframe.iterrows():
        pairs = [f"{c}: {row[c]}" for c in cols if str(row[c]).strip() != ""]
        rows_text.append(f"Row {int(idx) + 1} | " + " | ".join(pairs))

    step = max(3, group_size)
    overlap_rows = 2 if step > 4 else 1
    idx_counter = 0
    pos = 0
    while pos < len(rows_text):
        end = min(len(rows_text), pos + step)
        body = "\n".join(rows_text[pos:end])
        chunk_text = f"{header}\n{body}"
        chunks.append(
            DocumentChunk(
                chunk_id=f"{doc.meta.filename}::csv_{idx_counter}",
                source_file=doc.meta.filename,
                section_label=f"Rows {pos + 1}-{end}",
                text=chunk_text,
                metadata={"extension": ".csv", "row_start": pos + 1, "row_end": end},
            )
        )
        idx_counter += 1
        if end >= len(rows_text):
            break
        pos = max(pos + 1, end - overlap_rows)
    return chunks


def chunk_documents(
    loaded_docs: list[LoadedDocument],
    config: RetrievalConfig,
) -> list[DocumentChunk]:
    """Chunk all loaded documents according to RetrievalConfig."""
    all_chunks: list[DocumentChunk] = []

    for doc in loaded_docs:
        if doc.meta.extension == ".csv" and doc.dataframe is not None:
            all_chunks.extend(_chunk_csv_document(doc, config.csv_row_group_size))
            continue

        chunk_idx = 0
        for section in doc.sections:
            pieces = _chunk_text_blocks(
                section.text,
                chunk_size=config.chunk_size,
                chunk_overlap=config.chunk_overlap,
                strategy=config.chunk_strategy,
            )
            for piece in pieces:
                all_chunks.append(
                    DocumentChunk(
                        chunk_id=f"{doc.meta.filename}::c{chunk_idx}",
                        source_file=doc.meta.filename,
                        section_label=section.label,
                        text=piece,
                        metadata={"extension": doc.meta.extension, "section": section.label},
                    )
                )
                chunk_idx += 1

    return all_chunks
