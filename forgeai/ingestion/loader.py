"""Multi-format document loader and metadata inspector for ForgeAI."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

try:
    import pymupdf as fitz  # PyMuPDF >= 1.24 / 2.x
except ImportError:  # pragma: no cover
    import fitz  # type: ignore[no-redef]
import pandas as pd
import pdfplumber

from forgeai.schemas.models import CorpusInventory, DocumentMeta

SUPPORTED_EXTENSIONS = {".pdf", ".csv", ".txt", ".md", ".json"}


@dataclass
class LoadedSection:
    label: str  # e.g. "Page 1", "Rows 1-20", "Section 1"
    text: str


@dataclass
class LoadedDocument:
    meta: DocumentMeta
    sections: list[LoadedSection] = field(default_factory=list)
    dataframe: Optional[pd.DataFrame] = None


def _extract_headings_from_text(text: str, limit: int = 12) -> list[str]:
    headings: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or len(line) > 90:
            continue
        if line.startswith("#"):
            headings.append(line.lstrip("# ").strip())
        elif re.match(r"^(\d+(\.\d+)*\.?\s+[A-Z]|[A-Z][A-Za-z0-9\s,&/-]{3,60}:?$)", line):
            if len(line.split()) <= 10 and not line.endswith("."):
                headings.append(line.rstrip(":"))
        if len(headings) >= limit:
            break
    # Deduplicate preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for h in headings:
        key = h.lower()
        if key not in seen:
            seen.add(key)
            unique.append(h)
    return unique[:limit]


def _load_pdf(path: Path, rel_path: str) -> LoadedDocument:
    sections: list[LoadedSection] = []
    full_text_parts: list[str] = []
    plumber_doc = None
    try:
        with fitz.open(str(path)) as doc:
            page_count = len(doc)
            for page_idx in range(page_count):
                page = doc.load_page(page_idx)
                text = page.get_text("text") or ""
                if len(text.strip()) < 30:
                    # Fallback lazily once per PDF for table-heavy/scanned-text pages
                    try:
                        if plumber_doc is None:
                            plumber_doc = pdfplumber.open(str(path))
                        if page_idx < len(plumber_doc.pages):
                            p_text = plumber_doc.pages[page_idx].extract_text() or ""
                            if len(p_text.strip()) > len(text.strip()):
                                text = p_text
                    except Exception:
                        pass
                cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
                if cleaned:
                    sections.append(LoadedSection(label=f"Page {page_idx + 1}", text=cleaned))
                    full_text_parts.append(cleaned)
    finally:
        if plumber_doc is not None:
            try:
                plumber_doc.close()
            except Exception:
                pass
    joined = "\n\n".join(full_text_parts)
    # Build multi-section preview spanning head + middle/tail so late sections aren't invisible to Groundability Guard
    if len(joined) <= 1800:
        preview = joined
    else:
        preview = joined[:1100] + "\n...\n" + joined[-700:]
    meta = DocumentMeta(
        filename=path.name,
        relative_path=rel_path,
        extension=".pdf",
        size_bytes=path.stat().st_size,
        char_count=len(joined),
        page_count=page_count,
        headings=_extract_headings_from_text(joined, limit=18),
        preview_text=preview,
    )
    return LoadedDocument(meta=meta, sections=sections)


def _load_csv(path: Path, rel_path: str) -> LoadedDocument:
    df = pd.read_csv(path)
    df = df.fillna("")
    cols = [str(c) for c in df.columns]
    row_lines: list[str] = []
    for idx, row in df.iterrows():
        pairs = [f"{col}: {row[col]}" for col in cols if str(row[col]).strip() != ""]
        row_lines.append(f"Row {int(idx) + 1} | " + " | ".join(pairs))

    schema_header = f"CSV Table '{path.name}' ({len(df)} rows). Columns: {', '.join(cols)}."
    joined = schema_header + "\n" + "\n".join(row_lines)
    sections = [LoadedSection(label=f"Table ({len(df)} rows)", text=joined)]
    meta = DocumentMeta(
        filename=path.name,
        relative_path=rel_path,
        extension=".csv",
        size_bytes=path.stat().st_size,
        char_count=len(joined),
        row_count=len(df),
        columns=cols,
        headings=[schema_header],
        preview_text="\n".join([schema_header] + row_lines[:6])[:600],
    )
    return LoadedDocument(meta=meta, sections=sections, dataframe=df)


def _load_text_or_md(path: Path, rel_path: str) -> LoadedDocument:
    text = path.read_text(encoding="utf-8", errors="replace")
    cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
    sections = [LoadedSection(label="Document", text=cleaned)]
    meta = DocumentMeta(
        filename=path.name,
        relative_path=rel_path,
        extension=path.suffix.lower(),
        size_bytes=path.stat().st_size,
        char_count=len(cleaned),
        headings=_extract_headings_from_text(cleaned),
        preview_text=cleaned[:600],
    )
    return LoadedDocument(meta=meta, sections=sections)


def _load_json(path: Path, rel_path: str) -> LoadedDocument:
    raw = path.read_text(encoding="utf-8", errors="replace")
    try:
        parsed = json.loads(raw)
        formatted = json.dumps(parsed, indent=2)
    except Exception:
        formatted = raw
    sections = [LoadedSection(label="JSON", text=formatted)]
    meta = DocumentMeta(
        filename=path.name,
        relative_path=rel_path,
        extension=".json",
        size_bytes=path.stat().st_size,
        char_count=len(formatted),
        headings=[],
        preview_text=formatted[:600],
    )
    return LoadedDocument(meta=meta, sections=sections)


def inspect_and_load_corpus(docs_dir: str | Path) -> tuple[CorpusInventory, list[LoadedDocument]]:
    """Scan a document directory, inspect metadata, and load all supported files."""
    root = Path(docs_dir).resolve()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Documents folder does not exist: {root}")

    loaded_docs: list[LoadedDocument] = []
    file_types: dict[str, int] = {}
    csv_schemas: dict[str, list[str]] = {}

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        ext = path.suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            continue
        rel = path.relative_to(root).as_posix()
        if ext == ".pdf":
            ld = _load_pdf(path, rel)
        elif ext == ".csv":
            ld = _load_csv(path, rel)
            csv_schemas[path.name] = ld.meta.columns
        elif ext in {".txt", ".md"}:
            ld = _load_text_or_md(path, rel)
        elif ext == ".json":
            ld = _load_json(path, rel)
        else:
            continue

        loaded_docs.append(ld)
        file_types[ext] = file_types.get(ext, 0) + 1

    inventory = CorpusInventory(
        docs_dir=str(root),
        total_files=len(loaded_docs),
        total_chars=sum(d.meta.char_count for d in loaded_docs),
        documents=[d.meta for d in loaded_docs],
        file_types=file_types,
        csv_schemas=csv_schemas,
    )
    return inventory, loaded_docs
