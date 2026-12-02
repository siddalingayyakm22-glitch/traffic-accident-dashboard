"""Correlation and numerical relationship analysis."""

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from backend.utils.helpers import sanitize_value


def compute_correlations(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Compute Pearson correlation matrix and meaningful scatter pairs for numeric columns."""
    if df.empty:
        return {"empty": True, "message": "No records match the current filter selection."}

    # Exclude internal helper columns (except _hour) and coordinate columns from correlation
    exclude_cols = {schema.get("latitude"), schema.get("longitude")}
    numeric_cols = [
        c for c in df.columns
        if not c.startswith("_")
        and c not in exclude_cols
        and pd.api.types.is_numeric_dtype(df[c])
        and df[c].nunique(dropna=True) > 1
    ]

    if len(numeric_cols) < 2:
        return {
            "empty": False,
            "available": False,
            "message": "Insufficient data for this analysis. At least two varying numeric columns are required.",
        }

    # Limit to 12 numeric columns for clean readability
    numeric_cols = numeric_cols[:12]
    corr_df = df[numeric_cols].corr(method="pearson")

    z = [[sanitize_value(val) for val in row] for row in corr_df.values]

    # Identify strongest non-trivial pairs for meaningful scatter plots (up to 2)
    pairs: List[Tuple[str, str, float]] = []
    for i in range(len(numeric_cols)):
        for j in range(i + 1, len(numeric_cols)):
            r = corr_df.iloc[i, j]
            if pd.notna(r):
                pairs.append((numeric_cols[i], numeric_cols[j], float(r)))

    pairs.sort(key=lambda t: abs(t[2]), reverse=True)
    scatter_plots: List[Dict[str, Any]] = []
    sev_col = schema.get("severity")

    for col_x, col_y, r_val in pairs[:2]:
        cols_needed = [col_x, col_y] + ([sev_col] if sev_col and sev_col in df.columns else [])
        sub = df[cols_needed].dropna(subset=[col_x, col_y])
        if len(sub) > 1000:
            sub = sub.sample(n=1000, random_state=42)
        if not sub.empty:
            scatter_plots.append({
                "x_col": col_x,
                "y_col": col_y,
                "pearson_r": round(r_val, 3),
                "x": [sanitize_value(v) for v in sub[col_x].tolist()],
                "y": [sanitize_value(v) for v in sub[col_y].tolist()],
                "severity": [str(v) for v in sub[sev_col].fillna("Unspecified").tolist()] if sev_col and sev_col in sub.columns else None,
            })

    return {
        "empty": False,
        "available": True,
        "columns": numeric_cols,
        "matrix": z,
        "scatter_plots": scatter_plots,
    }
