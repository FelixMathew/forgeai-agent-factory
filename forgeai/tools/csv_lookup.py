"""Safe CSV lookup, filtering, sorting, and aggregation tool scoped to docs_dir."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Optional

import pandas as pd


def _resolve_column(requested: str, columns: list[str]) -> Optional[str]:
    if not requested:
        return None
    if requested in columns:
        return requested
    norm_req = re.sub(r"[\s_-]+", "", requested.lower())
    for col in columns:
        if re.sub(r"[\s_-]+", "", col.lower()) == norm_req:
            return col
    for col in columns:
        if norm_req in re.sub(r"[\s_-]+", "", col.lower()):
            return col
    return None


def _resolve_csv_path(docs_dir: Path, filename: Optional[str]) -> Path:
    csv_files = sorted(docs_dir.rglob("*.csv"))
    if not csv_files:
        raise FileNotFoundError("No CSV files exist in the agent's document folder.")
    if not filename:
        if len(csv_files) == 1:
            return csv_files[0]
        names = [f.name for f in csv_files]
        raise ValueError(f"Multiple CSV files present ({names}); please specify 'filename'.")
    target_lower = Path(filename).name.lower()
    for f in csv_files:
        if f.name.lower() == target_lower:
            return f
    for f in csv_files:
        if target_lower in f.name.lower():
            return f
    raise FileNotFoundError(f"CSV file '{filename}' not found in docs_dir.")


def run_csv_lookup(
    docs_dir: str | Path,
    filename: Optional[str] = None,
    filter_column: Optional[str] = None,
    filter_value: Optional[str] = None,
    query: Optional[str] = None,
    sort_by: Optional[str] = None,
    descending: bool = False,
    aggregate: Optional[str] = None,
    agg_column: Optional[str] = None,
    limit: int = 10,
    **_extra: Any,
) -> dict[str, Any]:
    """Query, filter, sort, or aggregate a CSV file within docs_dir."""
    root = Path(docs_dir).resolve()
    csv_path = _resolve_csv_path(root, filename)
    df = pd.read_csv(csv_path)
    cols = [str(c) for c in df.columns]

    filtered = df.copy()
    if filter_column and filter_value is not None:
        col = _resolve_column(filter_column, cols)
        if not col:
            return {
                "ok": False,
                "error": f"Column '{filter_column}' not found. Available columns: {cols}",
            }
        val_str = str(filter_value).strip()
        num_match = re.match(r"^(<=|>=|<|>|==|=)\s*(-?\d+(?:\.\d+)?)$", val_str)
        if num_match:
            op, num_s = num_match.groups()
            num_val = float(num_s)
            series = pd.to_numeric(filtered[col], errors="coerce")
            if op == "<=":
                filtered = filtered[series <= num_val]
            elif op == ">=":
                filtered = filtered[series >= num_val]
            elif op == "<":
                filtered = filtered[series < num_val]
            elif op == ">":
                filtered = filtered[series > num_val]
            else:
                filtered = filtered[series == num_val]
        else:
            filtered = filtered[
                filtered[col].astype(str).str.lower().str.contains(val_str.lower(), regex=False, na=False)
            ]

    if query:
        q_tokens = [t.lower() for t in re.split(r"\s+", query.strip()) if t]
        if q_tokens:
            row_strs = filtered.astype(str).agg(" ".join, axis=1).str.lower()
            mask = pd.Series(True, index=filtered.index)
            for tok in q_tokens:
                mask = mask & row_strs.str.contains(tok, regex=False, na=False)
            if mask.any():
                filtered = filtered[mask]
            else:
                # Fallback: any token match
                any_mask = pd.Series(False, index=filtered.index)
                for tok in q_tokens:
                    any_mask = any_mask | row_strs.str.contains(tok, regex=False, na=False)
                filtered = filtered[any_mask]

    if sort_by:
        s_col = _resolve_column(sort_by, cols)
        if s_col:
            filtered = filtered.sort_values(by=s_col, ascending=not descending, kind="mergesort")

    agg_result: Any = None
    if aggregate:
        agg_l = aggregate.lower().strip()
        if agg_l == "count":
            agg_result = int(len(filtered))
        elif agg_column:
            a_col = _resolve_column(agg_column, cols)
            if a_col:
                numeric_vals = pd.to_numeric(filtered[a_col], errors="coerce").dropna()
                if not numeric_vals.empty:
                    if agg_l == "sum":
                        agg_result = round(float(numeric_vals.sum()), 4)
                    elif agg_l in {"avg", "mean"}:
                        agg_result = round(float(numeric_vals.mean()), 4)
                    elif agg_l == "min":
                        agg_result = round(float(numeric_vals.min()), 4)
                    elif agg_l == "max":
                        agg_result = round(float(numeric_vals.max()), 4)

    capped_limit = max(1, min(int(limit or 10), 25))
    records = filtered.head(capped_limit).fillna("").to_dict(orient="records")
    return {
        "ok": True,
        "filename": csv_path.name,
        "columns": cols,
        "matched_row_count": int(len(filtered)),
        "returned_rows": records,
        "aggregate": {aggregate: agg_result, "column": agg_column} if aggregate else None,
    }
