"""Accident hotspot detection using DBSCAN spatial clustering or statistical z-score ranking."""

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

from backend.utils.helpers import classify_severity_bucket, sanitize_value


def compute_hotspots(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Identify statistically significant accident hotspots with transparent methodology."""
    if df.empty:
        return {"empty": True, "message": "No records match the current filter selection."}

    lat_col = schema.get("latitude")
    lon_col = schema.get("longitude")
    loc_col = schema.get("location")
    sev_col = schema.get("severity")

    has_coords = bool(
        lat_col and lon_col and lat_col in df.columns and lon_col in df.columns
        and df[[lat_col, lon_col]].dropna().shape[0] >= 10
    )

    if has_coords:
        pts = df.dropna(subset=[lat_col, lon_col]).copy()
        # Cap at 10,000 points for responsive DBSCAN
        if len(pts) > 10000:
            pts = pts.sample(n=10000, random_state=42)

        coords_rad = np.radians(pts[[lat_col, lon_col]].to_numpy(dtype=float))
        earth_radius_km = 6371.0088
        eps_km = 1.0
        min_samples = max(5, int(len(pts) * 0.01))
        min_samples = min(min_samples, 30)

        db = DBSCAN(eps=eps_km / earth_radius_km, min_samples=min_samples, metric="haversine")
        labels = db.fit_predict(coords_rad)
        pts["_cluster"] = labels

        clusters: List[Dict[str, Any]] = []
        for cid, grp in pts[pts["_cluster"] >= 0].groupby("_cluster"):
            severe_pct = None
            if sev_col and sev_col in grp.columns:
                buckets = grp[sev_col].apply(classify_severity_bucket)
                severe_pct = round(float(buckets.isin(["fatal", "serious"]).mean() * 100.0), 1)
            loc_name = (
                str(grp[loc_col].dropna().mode().iloc[0])
                if loc_col and loc_col in grp.columns and grp[loc_col].notna().sum() > 0
                else f"Cluster {int(cid) + 1}"
            )
            clusters.append({
                "cluster_id": int(cid) + 1,
                "label": loc_name,
                "accident_count": int(len(grp)),
                "center_lat": sanitize_value(float(grp[lat_col].mean())),
                "center_lon": sanitize_value(float(grp[lon_col].mean())),
                "severe_rate_pct": severe_pct,
            })

        clusters.sort(key=lambda c: c["accident_count"], reverse=True)
        return {
            "empty": False,
            "available": True,
            "method": "DBSCAN Spatial Clustering (Haversine Distance)",
            "explanation": (
                f"Identified dense spatial clusters using DBSCAN with a {eps_km:.1f} km radius "
                f"(haversine distance) and a minimum cluster density of {min_samples} accidents "
                f"(1% of analyzed points, bounded between 5 and 30). Noise points outside dense "
                f"clusters are excluded from hotspot rankings."
            ),
            "total_points_analyzed": int(len(pts)),
            "cluster_count": len(clusters),
            "hotspots": clusters[:15],
        }

    # Fallback to statistical z-score hotspot detection on location categories
    if loc_col and loc_col in df.columns and df[loc_col].notna().sum() >= 3:
        counts = df[loc_col].dropna().astype(str).value_counts()
        if len(counts) < 3:
            return {
                "empty": False,
                "available": False,
                "message": "Insufficient location diversity (fewer than 3 unique locations) for hotspot comparison.",
            }
        mean_c = float(counts.mean())
        std_c = float(counts.std(ddof=0))
        if std_c == 0:
            return {
                "empty": False,
                "available": False,
                "message": "All locations have identical accident counts; no statistical hotspots exist.",
            }

        z_scores = (counts - mean_c) / std_c
        hotspot_locs = z_scores[z_scores >= 1.0]

        hotspots: List[Dict[str, Any]] = []
        for loc_name, z_val in hotspot_locs.items():
            cnt = int(counts[loc_name])
            severe_pct = None
            if sev_col and sev_col in df.columns:
                sub = df[df[loc_col].astype(str) == loc_name]
                buckets = sub[sev_col].apply(classify_severity_bucket)
                severe_pct = round(float(buckets.isin(["fatal", "serious"]).mean() * 100.0), 1)
            hotspots.append({
                "label": str(loc_name),
                "accident_count": cnt,
                "z_score": round(float(z_val), 2),
                "severe_rate_pct": severe_pct,
            })

        return {
            "empty": False,
            "available": True,
            "method": "Statistical Z-Score Frequency Concentration",
            "explanation": (
                f"Because geographic coordinates are absent, locations are evaluated against the "
                f"dataset mean ({mean_c:.1f} accidents, SD = {std_c:.1f}). Areas with z-score ≥ 1.0 "
                f"standard deviations above the mean are flagged as statistical hotspots."
            ),
            "mean_count": round(mean_c, 1),
            "std_count": round(std_c, 1),
            "hotspots": hotspots[:15],
        }

    return {
        "empty": False,
        "available": False,
        "message": "Insufficient data for this analysis. Neither coordinates nor location names are available.",
    }
