"""Weather and road condition analysis, including cross-tabulated heatmaps."""

from typing import Any, Dict, List, Optional

import pandas as pd

from backend.analysis.severity_analysis import _stacked_breakdown
from backend.utils.helpers import sanitize_value


def _crosstab_heatmap(df: pd.DataFrame, row_col: str, col_col: str, max_rows: int = 10, max_cols: int = 10) -> Dict[str, Any]:
    sub = df.dropna(subset=[row_col, col_col])
    if sub.empty:
        return {"available": False, "message": "Insufficient data for this analysis."}

    top_r = sub[row_col].astype(str).value_counts().head(max_rows).index.tolist()
    if col_col == "_time_period":
        period_order = ["Morning (06-11)", "Afternoon (12-16)", "Evening (17-20)", "Night (21-05)"]
        present = set(sub[col_col].astype(str).unique())
        top_c = [p for p in period_order if p in present]
    else:
        top_c = sub[col_col].astype(str).value_counts().head(max_cols).index.tolist()

    sub = sub[sub[row_col].astype(str).isin(top_r) & sub[col_col].astype(str).isin(top_c)]
    ct = pd.crosstab(sub[row_col].astype(str), sub[col_col].astype(str))
    ct = ct.reindex(index=top_r, columns=top_c, fill_value=0)

    return {
        "available": True,
        "y": [str(r) for r in ct.index.tolist()],
        "x": [str(c) for c in ct.columns.tolist()],
        "z": [[int(v) for v in row] for row in ct.values],
    }


def compute_conditions_analysis(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Analyze weather and road conditions and their interactions with severity and time."""
    if df.empty:
        return {"empty": True, "message": "No records match the current filter selection."}

    weather_col = schema.get("weather")
    road_col = schema.get("road_condition")
    sev_col = schema.get("severity")
    vis_col = schema.get("visibility")

    has_weather = bool(weather_col and weather_col in df.columns and df[weather_col].notna().sum() > 0)
    has_road = bool(road_col and road_col in df.columns and df[road_col].notna().sum() > 0)

    if not has_weather and not has_road:
        return {
            "empty": False,
            "available": False,
            "message": "Insufficient data for this analysis. No weather or road condition columns were detected.",
        }

    weather_counts: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    weather_vs_severity: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    weather_vs_time: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}

    if has_weather:
        wc = df[weather_col].dropna().astype(str).value_counts().head(12)
        weather_counts = {
            "available": True,
            "labels": wc.index.tolist(),
            "counts": [int(v) for v in wc.values],
        }
        if sev_col and sev_col in df.columns:
            weather_vs_severity = _stacked_breakdown(df, weather_col, sev_col, top_n=10)
        if "_time_period" in df.columns:
            weather_vs_time = _crosstab_heatmap(df, weather_col, "_time_period", max_rows=8)

    road_counts: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    road_vs_severity: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    road_vs_time: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}

    if has_road:
        rc = df[road_col].dropna().astype(str).value_counts().head(12)
        road_counts = {
            "available": True,
            "labels": rc.index.tolist(),
            "counts": [int(v) for v in rc.values],
        }
        if sev_col and sev_col in df.columns:
            road_vs_severity = _stacked_breakdown(df, road_col, sev_col, top_n=10)
        if "_time_period" in df.columns:
            road_vs_time = _crosstab_heatmap(df, road_col, "_time_period", max_rows=8)

    road_x_weather: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if has_weather and has_road:
        road_x_weather = _crosstab_heatmap(df, road_col, weather_col, max_rows=8, max_cols=8)

    visibility_box: Dict[str, Any] = {"available": False}
    if vis_col and vis_col in df.columns and pd.api.types.is_numeric_dtype(df[vis_col]) and sev_col and sev_col in df.columns:
        sub = df.dropna(subset=[vis_col, sev_col])
        if not sub.empty:
            groups: List[Dict[str, Any]] = []
            for sev_label, grp in sub.groupby(sub[sev_col].astype(str)):
                vals = [sanitize_value(v) for v in grp[vis_col].dropna().head(1000).tolist()]
                if vals:
                    groups.append({"label": sev_label, "values": vals})
            if groups:
                visibility_box = {"available": True, "metric": vis_col, "groups": groups}

    return {
        "empty": False,
        "available": True,
        "weather": {
            "counts": weather_counts,
            "vs_severity": weather_vs_severity,
            "vs_time": weather_vs_time,
        },
        "road": {
            "counts": road_counts,
            "vs_severity": road_vs_severity,
            "vs_time": road_vs_time,
            "vs_weather": road_x_weather,
        },
        "visibility_box": visibility_box,
    }
