"""Transparent data cleaning, temporal extraction, and data-quality inspection."""

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from backend.utils.helpers import sanitize_value

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTH_NAMES = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
}


def _assign_time_period(hour: float) -> Optional[str]:
    """Classify an hour (0-23) into Morning, Afternoon, Evening, or Night."""
    if pd.isna(hour):
        return None
    h = int(hour)
    if 6 <= h < 12:
        return "Morning (06-11)"
    if 12 <= h < 17:
        return "Afternoon (12-16)"
    if 17 <= h < 21:
        return "Evening (17-20)"
    return "Night (21-05)"


def clean_dataset(
    raw_df: pd.DataFrame,
    schema: Dict[str, Optional[str]],
) -> Tuple[pd.DataFrame, List[str]]:
    """Clean a copy of raw_df without mutating raw_df and log all operations."""
    df = raw_df.copy()
    log: List[str] = []

    # 1. Strip whitespace and normalize common null placeholders in object/string columns
    obj_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    stripped_count = 0
    for col in obj_cols:
        before = df[col].copy()
        cleaned_series = df[col].astype(str).str.strip()
        # Preserve original NaN
        cleaned_series = cleaned_series.where(df[col].notna(), np.nan)
        cleaned_series = cleaned_series.replace(
            {"": np.nan, "nan": np.nan, "None": np.nan, "null": np.nan, "N/A": np.nan, "NA": np.nan}
        )
        if not cleaned_series.equals(before):
            stripped_count += 1
        df[col] = cleaned_series
    if stripped_count > 0:
        log.append(f"Trimmed whitespace and standardized null placeholders across {stripped_count} text column(s).")

    # 2. Remove exact duplicate rows
    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        df = df.drop_duplicates().reset_index(drop=True)
        log.append(f"Removed {dup_count} exact duplicate row(s).")
    else:
        log.append("Checked for duplicate rows: 0 exact duplicates found.")

    # 3. Coerce numeric analytical columns safely
    numeric_roles = [
        "latitude", "longitude", "driver_age", "driver_experience",
        "speed", "visibility", "vehicles_involved", "traffic_volume", "casualties",
    ]
    for role in numeric_roles:
        col = schema.get(role)
        if col and col in df.columns and not pd.api.types.is_numeric_dtype(df[col]):
            before_na = int(df[col].isna().sum())
            df[col] = pd.to_numeric(df[col], errors="coerce")
            after_na = int(df[col].isna().sum())
            coerced = max(0, after_na - before_na)
            if coerced > 0:
                log.append(f"Converted '{col}' to numeric; {coerced} non-numeric value(s) set to missing.")

    # Validate coordinate bounds
    lat_col = schema.get("latitude")
    lon_col = schema.get("longitude")
    if lat_col and lon_col and lat_col in df.columns and lon_col in df.columns:
        invalid_coords = (
            (df[lat_col] < -90) | (df[lat_col] > 90) |
            (df[lon_col] < -180) | (df[lon_col] > 180)
        )
        invalid_count = int(invalid_coords.sum())
        if invalid_count > 0:
            df.loc[invalid_coords, [lat_col, lon_col]] = np.nan
            log.append(f"Cleared {invalid_count} out-of-range geographic coordinate pair(s).")

    # 4. Parse temporal fields into internal analysis columns (_year, _month, _day_of_week, _hour, etc.)
    date_col = schema.get("date")
    time_col = schema.get("time")

    if date_col and date_col in df.columns:
        parsed_dt = pd.to_datetime(df[date_col], errors="coerce", format="mixed")
        valid_dt = int(parsed_dt.notna().sum())
        if valid_dt > 0:
            df["_parsed_date"] = parsed_dt
            df["_year"] = parsed_dt.dt.year.astype("Int64")
            df["_month"] = parsed_dt.dt.month.astype("Int64")
            df["_month_name"] = df["_month"].map(MONTH_NAMES)
            df["_day_of_week"] = parsed_dt.dt.day_name()
            # Only extract hour from date if it actually has non-zero time or no separate time column
            if parsed_dt.dt.hour.nunique() > 1 or not time_col:
                df["_hour"] = parsed_dt.dt.hour.astype("Int64")
            log.append(f"Parsed '{date_col}' into date/time components ({valid_dt} valid records).")
        else:
            log.append(f"Attempted to parse '{date_col}' as dates, but no valid timestamps were recognized.")

    # Extract hour from separate time column if present
    if time_col and time_col in df.columns:
        parsed_time = pd.to_datetime(df[time_col].astype(str), errors="coerce", format="mixed")
        if parsed_time.notna().sum() > 0:
            df["_hour"] = parsed_time.dt.hour.astype("Int64")
            log.append(f"Extracted hour of day from '{time_col}'.")

    # Fallback to explicit year / month / day_of_week / hour columns if not already derived
    if "_year" not in df.columns and schema.get("year"):
        yr_col = schema["year"]
        df["_year"] = pd.to_numeric(df[yr_col], errors="coerce").astype("Int64")
        log.append(f"Using '{yr_col}' for year analysis.")

    if "_month" not in df.columns and schema.get("month"):
        mo_col = schema["month"]
        mo_num = pd.to_numeric(df[mo_col], errors="coerce")
        if mo_num.notna().sum() > 0:
            df["_month"] = mo_num.astype("Int64")
            df["_month_name"] = df["_month"].map(MONTH_NAMES)
        else:
            df["_month_name"] = df[mo_col].astype(str).str[:3]
        log.append(f"Using '{mo_col}' for monthly analysis.")

    if "_day_of_week" not in df.columns and schema.get("day_of_week"):
        dow_col = schema["day_of_week"]
        df["_day_of_week"] = df[dow_col].astype(str).str.strip().str.title()
        log.append(f"Using '{dow_col}' for day-of-week analysis.")

    if "_hour" not in df.columns and schema.get("hour"):
        hr_col = schema["hour"]
        hr_num = pd.to_numeric(df[hr_col], errors="coerce")
        hr_num = hr_num.where((hr_num >= 0) & (hr_num <= 23))
        df["_hour"] = hr_num.astype("Int64")
        log.append(f"Using '{hr_col}' for hourly analysis.")

    if "_hour" in df.columns:
        df["_time_period"] = df["_hour"].apply(_assign_time_period)

    if "_day_of_week" in df.columns:
        df["_is_weekend"] = df["_day_of_week"].isin(["Saturday", "Sunday"]).map(
            {True: "Weekend", False: "Weekday"}
        )

    if len(log) == 1:
        log.append("No structural anomalies required correction.")

    return df, log


def inspect_quality(
    raw_df: pd.DataFrame,
    cleaned_df: pd.DataFrame,
    schema: Dict[str, Optional[str]],
    cleaning_log: List[str],
) -> Dict[str, Any]:
    """Compute transparent data-quality metrics on the dataset."""
    raw_rows, raw_cols = raw_df.shape
    clean_rows, _ = cleaned_df.shape

    # Exclude internal _ columns from user-facing column inspection
    user_cols = [c for c in raw_df.columns]
    total_cells = max(1, raw_rows * raw_cols)
    total_missing = int(raw_df.isna().sum().sum())
    dup_rows = int(raw_df.duplicated().sum())

    completeness = 1.0 - (total_missing / total_cells)
    uniqueness = 1.0 - (dup_rows / max(1, raw_rows))
    quality_score = round((0.7 * completeness + 0.3 * uniqueness) * 100.0, 1)

    numeric_cols = [c for c in user_cols if pd.api.types.is_numeric_dtype(cleaned_df[c])]
    categorical_cols = [c for c in user_cols if c not in numeric_cols]

    column_details = []
    for col in user_cols:
        missing_cnt = int(raw_df[col].isna().sum())
        missing_pct = round((missing_cnt / max(1, raw_rows)) * 100.0, 2)
        unique_cnt = int(raw_df[col].nunique(dropna=True))
        dtype_str = str(cleaned_df[col].dtype) if col in cleaned_df.columns else str(raw_df[col].dtype)
        sample_vals = [sanitize_value(v) for v in raw_df[col].dropna().head(3).tolist()]
        column_details.append({
            "column": col,
            "dtype": dtype_str,
            "kind": "Numeric" if col in numeric_cols else "Categorical / Text",
            "missing_count": missing_cnt,
            "missing_pct": missing_pct,
            "unique_count": unique_cnt,
            "sample_values": sample_vals,
        })

    return {
        "raw_rows": raw_rows,
        "cleaned_rows": clean_rows,
        "columns_count": raw_cols,
        "duplicate_rows": dup_rows,
        "total_missing_cells": total_missing,
        "completeness_pct": round(completeness * 100.0, 2),
        "uniqueness_pct": round(uniqueness * 100.0, 2),
        "quality_score": quality_score,
        "score_formula": "0.70 × Completeness (%) + 0.30 × Uniqueness (%)",
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "detected_schema": {k: v for k, v in schema.items() if v is not None},
        "column_details": column_details,
        "cleaning_log": cleaning_log,
    }
