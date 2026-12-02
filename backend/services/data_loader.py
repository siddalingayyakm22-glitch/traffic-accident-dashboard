"""Dataset loading, validation, and automatic schema detection."""

import re
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

from backend.config import ALLOWED_EXTENSIONS, COLUMN_ALIASES


class DatasetLoadError(Exception):
    """Raised when a dataset file cannot be loaded or fails validation."""


def _normalize_col_name(name: str) -> str:
    """Normalize a column header for alias matching."""
    cleaned = re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower())
    return cleaned.strip("_")


def load_file(file_path: Path) -> pd.DataFrame:
    """Load a CSV or Excel file into a pandas DataFrame with validation."""
    if not file_path.exists():
        raise DatasetLoadError(f"Dataset file not found: {file_path.name}")

    ext = file_path.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DatasetLoadError(
            f"Unsupported file format '{ext}'. Please upload a CSV (.csv) or Excel (.xlsx, .xls) file."
        )

    if file_path.stat().st_size == 0:
        raise DatasetLoadError("The uploaded file is empty (0 bytes).")

    try:
        if ext == ".csv":
            try:
                df = pd.read_csv(file_path, encoding="utf-8", low_memory=False)
            except UnicodeDecodeError:
                df = pd.read_csv(file_path, encoding="latin-1", low_memory=False)
        else:
            try:
                df = pd.read_excel(file_path)
            except ImportError as exc:
                raise DatasetLoadError(
                    "Excel reading requires 'openpyxl'. Please install openpyxl or upload a CSV file."
                ) from exc
    except DatasetLoadError:
        raise
    except pd.errors.EmptyDataError as exc:
        raise DatasetLoadError("The file contains no data rows or columns.") from exc
    except pd.errors.ParserError as exc:
        raise DatasetLoadError(f"Could not parse file structure: {exc}") from exc
    except Exception as exc:
        raise DatasetLoadError(f"Failed to read file '{file_path.name}': {exc}") from exc

    if df.empty or len(df.columns) == 0:
        raise DatasetLoadError("The dataset has 0 rows or 0 columns.")

    # Ensure column names are clean strings
    df.columns = [str(c).strip() for c in df.columns]
    return df


def detect_schema(df: pd.DataFrame) -> Dict[str, Optional[str]]:
    """Map canonical analytical roles to actual dataset column names.

    Only maps columns that genuinely exist in the dataset. Never invents columns.
    """
    norm_to_orig = {_normalize_col_name(c): c for c in df.columns}
    schema: Dict[str, Optional[str]] = {role: None for role in COLUMN_ALIASES}
    used_cols = set()

    # Pass 1: Exact normalized alias match
    for role, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in norm_to_orig and norm_to_orig[alias] not in used_cols:
                schema[role] = norm_to_orig[alias]
                used_cols.add(norm_to_orig[alias])
                break

    # Pass 2: Substring match for unmapped roles
    for role, aliases in COLUMN_ALIASES.items():
        if schema[role] is not None:
            continue
        for norm_col, orig_col in norm_to_orig.items():
            if orig_col in used_cols:
                continue
            if any(alias in norm_col for alias in aliases if len(alias) >= 4):
                schema[role] = orig_col
                used_cols.add(orig_col)
                break

    # Validate coordinate columns actually contain plausible numeric coordinates
    for coord_role, (low, high) in [("latitude", (-90.0, 90.0)), ("longitude", (-180.0, 180.0))]:
        col = schema.get(coord_role)
        if col is not None:
            vals = pd.to_numeric(df[col], errors="coerce").dropna()
            if vals.empty or not ((vals >= low) & (vals <= high)).mean() > 0.8:
                schema[coord_role] = None

    return schema
