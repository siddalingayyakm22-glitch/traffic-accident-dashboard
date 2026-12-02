"""Overview metrics and primary summary visualizations."""

from typing import Any, Dict, List, Optional

import pandas as pd

from backend.utils.helpers import classify_severity_bucket, sanitize_value


def _top_mode(series: pd.Series) -> Optional[str]:
    clean = series.dropna()
    if clean.empty:
        return None
    return str(clean.value_counts().index[0])


def compute_overview(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Compute overview KPIs and 4 focused overview charts."""
    total = int(len(df))
    if total == 0:
        return {
            "empty": True,
            "message": "No records match the current filter selection.",
            "kpis": {"total_accidents": 0},
        }

    sev_col = schema.get("severity")
    loc_col = schema.get("location")
    weather_col = schema.get("weather")
    road_col = schema.get("road_condition")

    fatal_count = None
    serious_count = None
    severity_dist: List[Dict[str, Any]] = []

    if sev_col and sev_col in df.columns:
        buckets = df[sev_col].apply(classify_severity_bucket)
        fatal_count = int((buckets == "fatal").sum())
        serious_count = int((buckets == "serious").sum())

        vc = df[sev_col].fillna("Unspecified").astype(str).value_counts()
        for label, count in vc.items():
            severity_dist.append({
                "label": label,
                "count": int(count),
                "pct": round(int(count) / total * 100, 1),
                "bucket": classify_severity_bucket(label),
            })

    most_affected_location = _top_mode(df[loc_col]) if loc_col and loc_col in df.columns else None
    most_common_weather = _top_mode(df[weather_col]) if weather_col and weather_col in df.columns else None
    most_common_road = _top_mode(df[road_col]) if road_col and road_col in df.columns else None

    most_common_time = None
    if "_time_period" in df.columns:
        most_common_time = _top_mode(df["_time_period"])
    elif "_hour" in df.columns:
        top_hr = _top_mode(df["_hour"])
        if top_hr is not None:
            most_common_time = f"{int(float(top_hr)):02d}:00"

    # Chart 1: Trend over time (monthly if >=2 months, else yearly)
    trend_data: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if "_parsed_date" in df.columns and df["_parsed_date"].notna().sum() > 0:
        valid_dates = df.dropna(subset=["_parsed_date"]).copy()
        valid_dates["_ym"] = valid_dates["_parsed_date"].dt.to_period("M").astype(str)
        counts = valid_dates.groupby("_ym").size().sort_index()
        if len(counts) >= 2:
            trend_data = {
                "available": True,
                "granularity": "Monthly",
                "x": counts.index.tolist(),
                "y": [int(v) for v in counts.values],
            }
        elif "_year" in df.columns:
            yr_counts = df["_year"].dropna().astype(int).value_counts().sort_index()
            trend_data = {
                "available": True,
                "granularity": "Yearly",
                "x": [str(y) for y in yr_counts.index.tolist()],
                "y": [int(v) for v in yr_counts.values],
            }
    elif "_year" in df.columns and df["_year"].notna().sum() > 0:
        yr_counts = df["_year"].dropna().astype(int).value_counts().sort_index()
        trend_data = {
            "available": True,
            "granularity": "Yearly",
            "x": [str(y) for y in yr_counts.index.tolist()],
            "y": [int(v) for v in yr_counts.values],
        }

    # Chart 2: Severity distribution
    severity_chart: Dict[str, Any] = {
        "available": bool(severity_dist),
        "items": severity_dist,
        "message": "Insufficient data for this analysis." if not severity_dist else None,
    }

    # Chart 3: Top locations (top 10)
    location_chart: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if loc_col and loc_col in df.columns and df[loc_col].notna().sum() > 0:
        top_locs = df[loc_col].dropna().astype(str).value_counts().head(10)
        location_chart = {
            "available": True,
            "labels": top_locs.index.tolist()[::-1],
            "counts": [int(v) for v in top_locs.values][::-1],
        }

    # Chart 4: Accidents by hour of day (or time period)
    time_chart: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if "_hour" in df.columns and df["_hour"].notna().sum() > 0:
        hr_counts = df["_hour"].dropna().astype(int).value_counts().reindex(range(24), fill_value=0)
        time_chart = {
            "available": True,
            "kind": "hour",
            "x": [f"{h:02d}:00" for h in range(24)],
            "y": [int(v) for v in hr_counts.values],
        }
    elif "_time_period" in df.columns and df["_time_period"].notna().sum() > 0:
        order = ["Morning (06-11)", "Afternoon (12-16)", "Evening (17-20)", "Night (21-05)"]
        tp_counts = df["_time_period"].dropna().value_counts()
        labels = [p for p in order if p in tp_counts.index]
        time_chart = {
            "available": True,
            "kind": "period",
            "x": labels,
            "y": [int(tp_counts[p]) for p in labels],
        }

    return {
        "empty": False,
        "kpis": {
            "total_accidents": total,
            "fatal_accidents": fatal_count,
            "serious_accidents": serious_count,
            "most_affected_location": sanitize_value(most_affected_location),
            "most_common_time": sanitize_value(most_common_time),
            "most_common_weather": sanitize_value(most_common_weather),
            "most_common_road": sanitize_value(most_common_road),
        },
        "charts": {
            "trend": trend_data,
            "severity": severity_chart,
            "locations": location_chart,
            "time_of_day": time_chart,
        },
    }
