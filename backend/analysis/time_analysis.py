"""Temporal accident analysis: year, month, day of week, hour, periods, weekday/weekend, and heatmap."""

from typing import Any, Dict, Optional

import pandas as pd

from backend.services.data_cleaner import DAY_ORDER, MONTH_NAMES


def compute_time_analysis(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Compute time-based accident patterns and day-by-hour heatmap."""
    if df.empty:
        return {"empty": True, "message": "No records match the current filter selection."}

    has_any_time = any(c in df.columns for c in ["_year", "_month", "_day_of_week", "_hour"])
    if not has_any_time:
        return {
            "empty": False,
            "available": False,
            "message": "Insufficient data for this analysis. No date or time columns were detected.",
        }

    # 1. By Year
    by_year: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if "_year" in df.columns and df["_year"].notna().sum() > 0:
        yc = df["_year"].dropna().astype(int).value_counts().sort_index()
        by_year = {
            "available": True,
            "x": [str(y) for y in yc.index.tolist()],
            "y": [int(v) for v in yc.values],
        }

    # 2. By Month
    by_month: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if "_month" in df.columns and df["_month"].notna().sum() > 0:
        mc = df["_month"].dropna().astype(int).value_counts().reindex(range(1, 13), fill_value=0)
        by_month = {
            "available": True,
            "x": [MONTH_NAMES[m] for m in range(1, 13)],
            "y": [int(v) for v in mc.values],
        }

    # 3. By Day of Week
    by_day: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if "_day_of_week" in df.columns and df["_day_of_week"].notna().sum() > 0:
        dc = df["_day_of_week"].dropna().astype(str).value_counts()
        ordered = [d for d in DAY_ORDER if d in dc.index]
        extras = [d for d in dc.index if d not in DAY_ORDER]
        days = ordered + extras
        by_day = {
            "available": True,
            "x": days,
            "y": [int(dc[d]) for d in days],
        }

    # 4. By Hour
    by_hour: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if "_hour" in df.columns and df["_hour"].notna().sum() > 0:
        hc = df["_hour"].dropna().astype(int).value_counts().reindex(range(24), fill_value=0)
        by_hour = {
            "available": True,
            "x": [f"{h:02d}:00" for h in range(24)],
            "y": [int(v) for v in hc.values],
        }

    # 5. Time Period (Morning / Afternoon / Evening / Night)
    by_period: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if "_time_period" in df.columns and df["_time_period"].notna().sum() > 0:
        order = ["Morning (06-11)", "Afternoon (12-16)", "Evening (17-20)", "Night (21-05)"]
        pc = df["_time_period"].dropna().value_counts()
        labels = [p for p in order if p in pc.index]
        by_period = {
            "available": True,
            "x": labels,
            "y": [int(pc[p]) for p in labels],
        }

    # 6. Weekday vs Weekend
    weekday_weekend: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if "_is_weekend" in df.columns and df["_is_weekend"].notna().sum() > 0:
        wc = df["_is_weekend"].dropna().value_counts()
        weekday_weekend = {
            "available": True,
            "labels": wc.index.tolist(),
            "counts": [int(v) for v in wc.values],
        }

    # 7. Heatmap: Day of Week x Hour of Day
    heatmap: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if "_day_of_week" in df.columns and "_hour" in df.columns:
        sub = df.dropna(subset=["_day_of_week", "_hour"])
        if not sub.empty:
            pivot = pd.crosstab(sub["_day_of_week"], sub["_hour"].astype(int))
            pivot = pivot.reindex(index=[d for d in DAY_ORDER if d in pivot.index], columns=range(24), fill_value=0)
            heatmap = {
                "available": True,
                "days": pivot.index.tolist(),
                "hours": [f"{h:02d}:00" for h in range(24)],
                "z": [[int(v) for v in row] for row in pivot.values],
            }

    return {
        "empty": False,
        "available": True,
        "by_year": by_year,
        "by_month": by_month,
        "by_day": by_day,
        "by_hour": by_hour,
        "by_period": by_period,
        "weekday_weekend": weekday_weekend,
        "heatmap": heatmap,
    }
