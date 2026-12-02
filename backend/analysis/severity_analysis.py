"""Accident severity analysis across time, location, weather, and road conditions."""

from typing import Any, Dict, List, Optional

import pandas as pd

from backend.utils.helpers import classify_severity_bucket


def _stacked_breakdown(
    df: pd.DataFrame,
    group_col: str,
    sev_col: str,
    top_n: int = 10,
    sort_by_index: bool = False,
) -> Dict[str, Any]:
    """Build a stacked bar breakdown of severity across a grouping column."""
    sub = df.dropna(subset=[group_col, sev_col]).copy()
    if sub.empty:
        return {"available": False, "message": "Insufficient data for this analysis."}

    if sort_by_index:
        ct = pd.crosstab(sub[group_col], sub[sev_col].astype(str)).sort_index()
    else:
        top_cats = sub[group_col].astype(str).value_counts().head(top_n).index.tolist()
        sub = sub[sub[group_col].astype(str).isin(top_cats)]
        ct = pd.crosstab(sub[group_col].astype(str), sub[sev_col].astype(str))
        ct = ct.loc[ct.sum(axis=1).sort_values(ascending=False).index]

    categories = [str(c) for c in ct.index.tolist()]
    series: List[Dict[str, Any]] = []
    for sev_label in ct.columns:
        series.append({
            "name": str(sev_label),
            "bucket": classify_severity_bucket(sev_label),
            "values": [int(v) for v in ct[sev_label].values],
        })

    return {
        "available": True,
        "categories": categories,
        "series": series,
    }


def compute_severity_analysis(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Compute severity distribution and breakdowns by year, location, weather, and road condition."""
    if df.empty:
        return {"empty": True, "message": "No records match the current filter selection."}

    sev_col = schema.get("severity")
    if not sev_col or sev_col not in df.columns or df[sev_col].notna().sum() == 0:
        return {
            "empty": False,
            "available": False,
            "message": "Insufficient data for this analysis. No accident severity column was detected.",
        }

    total = int(len(df))
    vc = df[sev_col].fillna("Unspecified").astype(str).value_counts()
    distribution = [
        {
            "label": str(label),
            "count": int(cnt),
            "pct": round(int(cnt) / total * 100.0, 1),
            "bucket": classify_severity_bucket(label),
        }
        for label, cnt in vc.items()
    ]

    by_year = (
        _stacked_breakdown(df, "_year", sev_col, sort_by_index=True)
        if "_year" in df.columns and df["_year"].notna().sum() > 0
        else {"available": False, "message": "Insufficient data for this analysis."}
    )

    loc_col = schema.get("location")
    by_location = (
        _stacked_breakdown(df, loc_col, sev_col, top_n=10)
        if loc_col and loc_col in df.columns
        else {"available": False, "message": "Insufficient data for this analysis."}
    )

    weather_col = schema.get("weather")
    by_weather = (
        _stacked_breakdown(df, weather_col, sev_col, top_n=10)
        if weather_col and weather_col in df.columns
        else {"available": False, "message": "Insufficient data for this analysis."}
    )

    road_col = schema.get("road_condition")
    by_road = (
        _stacked_breakdown(df, road_col, sev_col, top_n=10)
        if road_col and road_col in df.columns
        else {"available": False, "message": "Insufficient data for this analysis."}
    )

    return {
        "empty": False,
        "available": True,
        "distribution": distribution,
        "by_year": by_year,
        "by_location": by_location,
        "by_weather": by_weather,
        "by_road": by_road,
    }
