"""Shared utility helpers for safe JSON conversion, pagination, and formatting."""

import math
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


def sanitize_value(val: Any) -> Any:
    """Convert numpy/pandas scalars and non-finite floats to JSON-safe Python types."""
    if val is None:
        return None
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating, float)):
        if math.isnan(float(val)) or math.isinf(float(val)):
            return None
        return round(float(val), 4)
    if isinstance(val, (np.bool_, bool)):
        return bool(val)
    if isinstance(val, (pd.Timestamp,)):
        if pd.isna(val):
            return None
        return val.isoformat()
    if pd.isna(val):
        return None
    return val


def sanitize_records(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sanitize a list of dictionaries for JSON serialization."""
    return [{k: sanitize_value(v) for k, v in row.items()} for row in records]


def classify_severity_bucket(val: Any) -> str:
    """Map raw severity labels into standardized severity buckets for color/iconography.

    Preserves original labels in charts while enabling consistent semantic grouping
    (fatal, serious, minor, other).
    """
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return "unknown"
    text = str(val).strip().lower()
    if any(k in text for k in ["fatal", "death", "killed", "4", "level 4", "catastrophic"]):
        return "fatal"
    if any(k in text for k in ["serious", "severe", "major", "high", "hospital", "3", "level 3"]):
        return "serious"
    if any(k in text for k in ["slight", "minor", "low", "light", "property", "pdo", "1", "2", "level 1", "level 2"]):
        return "minor"
    return "other"


def paginate_dataframe(
    df: pd.DataFrame,
    page: int = 1,
    page_size: int = 25,
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "asc",
    columns: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Search, sort, and paginate a DataFrame safely."""
    work = df
    if search and search.strip():
        q = search.strip().lower()
        mask = pd.Series(False, index=work.index)
        for col in work.columns:
            mask = mask | work[col].astype(str).str.lower().str.contains(q, regex=False, na=False)
        work = work[mask]

    total = int(len(work))

    if sort_by and sort_by in work.columns:
        ascending = sort_dir.lower() != "desc"
        work = work.sort_values(by=sort_by, ascending=ascending, na_position="last", kind="mergesort")

    page = max(1, page)
    page_size = max(1, min(200, page_size))
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    page = min(page, total_pages)

    start = (page - 1) * page_size
    end = start + page_size
    subset = work.iloc[start:end]

    if columns:
        valid_cols = [c for c in columns if c in subset.columns]
        if valid_cols:
            subset = subset[valid_cols]

    rows = sanitize_records(subset.to_dict(orient="records"))
    return {
        "rows": rows,
        "columns": list(subset.columns),
        "all_columns": list(df.columns),
        "page": page,
        "page_size": page_size,
        "total_rows": total,
        "total_pages": total_pages,
    }
