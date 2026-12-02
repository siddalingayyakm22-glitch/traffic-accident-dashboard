"""Dynamic human-readable analytical insights computed strictly from the active dataset."""

from typing import Any, Dict, List, Optional

import pandas as pd

from backend.utils.helpers import classify_severity_bucket


def compute_insights(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Generate concise, evidence-backed analytical findings from the dataset."""
    if df.empty:
        return {"empty": True, "insights": []}

    total = int(len(df))
    insights: List[Dict[str, str]] = []

    sev_col = schema.get("severity")
    loc_col = schema.get("location")
    weather_col = schema.get("weather")
    road_col = schema.get("road_condition")

    # 1. Temporal peak insight
    if "_time_period" in df.columns and df["_time_period"].notna().sum() > 0:
        vc = df["_time_period"].dropna().value_counts()
        top_period = str(vc.index[0])
        pct = round(int(vc.iloc[0]) / total * 100.0, 1)
        insights.append({
            "section": "Time Pattern",
            "statement": f"Accidents are most concentrated during {top_period}, accounting for {pct}% ({int(vc.iloc[0]):,} of {total:,}) of recorded incidents.",
        })

    if "_day_of_week" in df.columns and df["_day_of_week"].notna().sum() > 0:
        dc = df["_day_of_week"].dropna().value_counts()
        top_day = str(dc.index[0])
        low_day = str(dc.index[-1])
        insights.append({
            "section": "Weekly Cycle",
            "statement": f"{top_day} records the highest incident volume ({int(dc.iloc[0]):,} accidents), whereas {low_day} has the lowest ({int(dc.iloc[-1]):,}).",
        })

    # 2. Location concentration insight
    if loc_col and loc_col in df.columns and df[loc_col].notna().sum() > 0:
        lc = df[loc_col].dropna().astype(str).value_counts()
        top_loc = str(lc.index[0])
        top_pct = round(int(lc.iloc[0]) / total * 100.0, 1)
        insights.append({
            "section": "Location Concentration",
            "statement": f"{top_loc} is the most affected area with {int(lc.iloc[0]):,} recorded accidents ({top_pct}% of the filtered dataset).",
        })

    # 3. Severity distribution insight
    if sev_col and sev_col in df.columns and df[sev_col].notna().sum() > 0:
        sc = df[sev_col].dropna().astype(str).value_counts()
        top_sev = str(sc.index[0])
        top_sev_pct = round(int(sc.iloc[0]) / total * 100.0, 1)
        buckets = df[sev_col].apply(classify_severity_bucket)
        severe_total = int(buckets.isin(["fatal", "serious"]).sum())
        severe_pct = round(severe_total / total * 100.0, 1)
        insights.append({
            "section": "Severity Profile",
            "statement": f"'{top_sev}' is the most frequent severity classification ({top_sev_pct}%). Combined fatal and serious incidents represent {severe_pct}% ({severe_total:,} cases).",
        })

    # 4. Weather & road condition insight
    if weather_col and weather_col in df.columns and df[weather_col].notna().sum() > 0:
        wc = df[weather_col].dropna().astype(str).value_counts()
        w_top = str(wc.index[0])
        w_pct = round(int(wc.iloc[0]) / total * 100.0, 1)
        insights.append({
            "section": "Weather Conditions",
            "statement": f"The most common weather condition during recorded accidents is '{w_top}' ({w_pct}% of cases).",
        })

    # 5. Highest-risk condition combination (weather + road condition + severity)
    if weather_col and road_col and sev_col and all(c in df.columns for c in [weather_col, road_col, sev_col]):
        sub = df.dropna(subset=[weather_col, road_col, sev_col]).copy()
        if len(sub) >= 10:
            sub["_is_severe"] = sub[sev_col].apply(classify_severity_bucket).isin(["fatal", "serious"])
            grouped = sub.groupby([weather_col, road_col]).agg(
                count=(sev_col, "count"),
                severe_rate=("_is_severe", "mean"),
            )
            # Require at least 5 cases to avoid single-row noise
            eligible = grouped[grouped["count"] >= 5]
            if not eligible.empty:
                best_idx = eligible["severe_rate"].idxmax()
                best_rate = round(float(eligible.loc[best_idx, "severe_rate"] * 100.0), 1)
                best_count = int(eligible.loc[best_idx, "count"])
                insights.append({
                    "section": "High-Risk Combination",
                    "statement": (
                        f"Among condition pairs with at least 5 incidents, '{best_idx[0]}' weather combined with "
                        f"'{best_idx[1]}' road surface shows the highest severe-accident rate at {best_rate}% ({best_count:,} cases)."
                    ),
                })

    return {"empty": False, "insights": insights}
