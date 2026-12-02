"""Location analysis: frequency, severity concentration, and geographic coordinates."""

from typing import Any, Dict, List, Optional

import pandas as pd

from backend.utils.helpers import classify_severity_bucket, sanitize_value


def compute_location_analysis(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Analyze accident frequency and severity across locations and coordinates."""
    if df.empty:
        return {"empty": True, "message": "No records match the current filter selection."}

    loc_col = schema.get("location")
    sev_col = schema.get("severity")
    lat_col = schema.get("latitude")
    lon_col = schema.get("longitude")

    has_location = bool(loc_col and loc_col in df.columns and df[loc_col].notna().sum() > 0)
    has_coords = bool(
        lat_col and lon_col and lat_col in df.columns and lon_col in df.columns
        and df[[lat_col, lon_col]].dropna().shape[0] > 0
    )

    if not has_location and not has_coords:
        return {
            "empty": False,
            "available": False,
            "message": "Insufficient data for this analysis. No location or coordinate columns were detected.",
        }

    top_locations: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    high_severity_locations: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    concentration: Dict[str, Any] = {"available": False}

    if has_location:
        loc_series = df[loc_col].dropna().astype(str)
        vc = loc_series.value_counts()
        top_15 = vc.head(15)
        top_locations = {
            "available": True,
            "labels": top_15.index.tolist()[::-1],
            "counts": [int(v) for v in top_15.values][::-1],
            "total_unique_locations": int(vc.shape[0]),
        }

        top5_share = round(vc.head(5).sum() / max(1, vc.sum()) * 100.0, 1)
        concentration = {
            "available": True,
            "unique_locations": int(vc.shape[0]),
            "top5_share_pct": top5_share,
            "top_location": vc.index[0],
            "top_location_count": int(vc.iloc[0]),
        }

        if sev_col and sev_col in df.columns:
            sub = df.dropna(subset=[loc_col, sev_col]).copy()
            sub["_bucket"] = sub[sev_col].apply(classify_severity_bucket)
            sub["_is_severe"] = sub["_bucket"].isin(["fatal", "serious"])
            grouped = sub.groupby(loc_col).agg(
                total=(sev_col, "count"),
                severe=("_is_severe", "sum"),
            )
            grouped["severe_rate_pct"] = (grouped["severe"] / grouped["total"] * 100.0).round(1)
            # Rank by severe count descending, then severe rate
            top_sev = grouped.sort_values(["severe", "severe_rate_pct"], ascending=[False, False]).head(12)
            high_severity_locations = {
                "available": True,
                "locations": top_sev.index.astype(str).tolist()[::-1],
                "severe_counts": [int(v) for v in top_sev["severe"].values][::-1],
                "total_counts": [int(v) for v in top_sev["total"].values][::-1],
                "severe_rates": [float(v) for v in top_sev["severe_rate_pct"].values][::-1],
            }

    map_data: Dict[str, Any] = {
        "available": False,
        "message": "Geographic coordinates (latitude/longitude) are not present in this dataset.",
    }
    if has_coords:
        coord_cols = [lat_col, lon_col]
        if sev_col and sev_col in df.columns:
            coord_cols.append(sev_col)
        if loc_col and loc_col in df.columns:
            coord_cols.append(loc_col)
        pts_df = df[coord_cols].dropna(subset=[lat_col, lon_col])
        total_pts = int(len(pts_df))
        sampled = False
        if total_pts > 2500:
            pts_df = pts_df.sample(n=2500, random_state=42)
            sampled = True

        points: List[Dict[str, Any]] = []
        for _, row in pts_df.iterrows():
            sev_val = str(row[sev_col]) if sev_col and sev_col in pts_df.columns and pd.notna(row[sev_col]) else "Unspecified"
            loc_val = str(row[loc_col]) if loc_col and loc_col in pts_df.columns and pd.notna(row[loc_col]) else "Recorded Point"
            points.append({
                "lat": sanitize_value(float(row[lat_col])),
                "lon": sanitize_value(float(row[lon_col])),
                "severity": sev_val,
                "bucket": classify_severity_bucket(sev_val),
                "location": loc_val,
            })

        map_data = {
            "available": True,
            "center_lat": sanitize_value(float(pts_df[lat_col].mean())),
            "center_lon": sanitize_value(float(pts_df[lon_col].mean())),
            "total_points": total_pts,
            "displayed_points": len(points),
            "sampled": sampled,
            "points": points,
        }

    return {
        "empty": False,
        "available": True,
        "top_locations": top_locations,
        "high_severity_locations": high_severity_locations,
        "concentration": concentration,
        "map": map_data,
    }
