"""Vehicle and demographic analysis modules."""

from typing import Any, Dict, List, Optional

import pandas as pd

from backend.analysis.severity_analysis import _stacked_breakdown
from backend.utils.helpers import sanitize_value


def compute_vehicle_analysis(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Analyze vehicle types, vehicle counts, severity, and locations."""
    if df.empty:
        return {"empty": True, "message": "No records match the current filter selection."}

    vtype_col = schema.get("vehicle_type")
    vcount_col = schema.get("vehicles_involved")
    sev_col = schema.get("severity")
    loc_col = schema.get("location")

    has_vtype = bool(vtype_col and vtype_col in df.columns and df[vtype_col].notna().sum() > 0)
    has_vcount = bool(vcount_col and vcount_col in df.columns and df[vcount_col].notna().sum() > 0)

    if not has_vtype and not has_vcount:
        return {
            "empty": False,
            "available": False,
            "message": "Insufficient data for this analysis. No vehicle type or vehicle count columns were detected.",
        }

    ranking: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    vs_severity: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    vs_location: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}

    if has_vtype:
        vc = df[vtype_col].dropna().astype(str).value_counts().head(12)
        ranking = {
            "available": True,
            "labels": vc.index.tolist()[::-1],
            "counts": [int(v) for v in vc.values][::-1],
        }
        if sev_col and sev_col in df.columns:
            vs_severity = _stacked_breakdown(df, vtype_col, sev_col, top_n=10)
        if loc_col and loc_col in df.columns:
            sub = df.dropna(subset=[vtype_col, loc_col])
            top_v = sub[vtype_col].astype(str).value_counts().head(6).index.tolist()
            top_l = sub[loc_col].astype(str).value_counts().head(8).index.tolist()
            sub = sub[sub[vtype_col].astype(str).isin(top_v) & sub[loc_col].astype(str).isin(top_l)]
            if not sub.empty:
                ct = pd.crosstab(sub[loc_col].astype(str), sub[vtype_col].astype(str)).reindex(
                    index=top_l, columns=top_v, fill_value=0
                )
                vs_location = {
                    "available": True,
                    "y": ct.index.tolist(),
                    "x": ct.columns.tolist(),
                    "z": [[int(v) for v in row] for row in ct.values],
                }

    vehicles_involved: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if has_vcount:
        vc_num = df[vcount_col].dropna().astype(int).value_counts().sort_index().head(12)
        vehicles_involved = {
            "available": True,
            "x": [str(k) for k in vc_num.index.tolist()],
            "y": [int(v) for v in vc_num.values],
        }

    return {
        "empty": False,
        "available": True,
        "ranking": ranking,
        "vs_severity": vs_severity,
        "vehicles_involved": vehicles_involved,
        "vs_location": vs_location,
    }


def compute_demographics_analysis(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Analyze driver age, gender, and experience if those fields exist in the dataset."""
    if df.empty:
        return {"empty": True, "message": "No records match the current filter selection."}

    age_col = schema.get("driver_age")
    gender_col = schema.get("driver_gender")
    exp_col = schema.get("driver_experience")
    sev_col = schema.get("severity")

    has_age = bool(age_col and age_col in df.columns and pd.to_numeric(df[age_col], errors="coerce").notna().sum() > 0)
    has_gender = bool(gender_col and gender_col in df.columns and df[gender_col].notna().sum() > 0)
    has_exp = bool(exp_col and exp_col in df.columns and pd.to_numeric(df[exp_col], errors="coerce").notna().sum() > 0)

    if not has_age and not has_gender and not has_exp:
        return {
            "empty": False,
            "available": False,
            "message": "Insufficient data for this analysis. No demographic columns (driver age, gender, or experience) were detected.",
        }

    age_hist: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    age_vs_severity: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}

    if has_age:
        ages = pd.to_numeric(df[age_col], errors="coerce").dropna()
        ages = ages[(ages >= 10) & (ages <= 110)]
        if not ages.empty:
            age_hist = {
                "available": True,
                "values": [sanitize_value(v) for v in ages.head(5000).tolist()],
                "mean": sanitize_value(float(ages.mean())),
                "median": sanitize_value(float(ages.median())),
            }
            if sev_col and sev_col in df.columns:
                sub = df.loc[ages.index].dropna(subset=[sev_col])
                groups: List[Dict[str, Any]] = []
                for sev_label, grp in sub.groupby(sub[sev_col].astype(str)):
                    vals = [sanitize_value(v) for v in pd.to_numeric(grp[age_col], errors="coerce").dropna().head(1500).tolist()]
                    if vals:
                        groups.append({"label": sev_label, "values": vals})
                if groups:
                    age_vs_severity = {"available": True, "groups": groups}

    gender_vs_severity: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if has_gender:
        if sev_col and sev_col in df.columns:
            gender_vs_severity = _stacked_breakdown(df, gender_col, sev_col, top_n=8)
        else:
            gc = df[gender_col].dropna().astype(str).value_counts()
            gender_vs_severity = {
                "available": True,
                "categories": gc.index.tolist(),
                "series": [{"name": "Accidents", "bucket": "other", "values": [int(v) for v in gc.values]}],
            }

    exp_vs_severity: Dict[str, Any] = {"available": False, "message": "Insufficient data for this analysis."}
    if has_exp and sev_col and sev_col in df.columns:
        sub = df.dropna(subset=[exp_col, sev_col]).copy()
        sub[exp_col] = pd.to_numeric(sub[exp_col], errors="coerce")
        sub = sub.dropna(subset=[exp_col])
        if not sub.empty:
            groups = []
            for sev_label, grp in sub.groupby(sub[sev_col].astype(str)):
                vals = [sanitize_value(v) for v in grp[exp_col].head(1500).tolist()]
                if vals:
                    groups.append({"label": sev_label, "values": vals})
            if groups:
                exp_vs_severity = {"available": True, "groups": groups}

    return {
        "empty": False,
        "available": True,
        "age_distribution": age_hist,
        "age_vs_severity": age_vs_severity,
        "gender_vs_severity": gender_vs_severity,
        "experience_vs_severity": exp_vs_severity,
    }
