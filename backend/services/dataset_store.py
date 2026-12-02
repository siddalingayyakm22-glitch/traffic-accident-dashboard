"""Thread-safe in-memory dataset store with filtering and caching."""

from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, List, Optional

import pandas as pd

from backend.config import ALLOWED_EXTENSIONS, DATA_PROCESSED_DIR, DATA_RAW_DIR
from backend.services.data_cleaner import DAY_ORDER, clean_dataset, inspect_quality
from backend.services.data_loader import DatasetLoadError, detect_schema, load_file
from backend.utils.helpers import sanitize_value


class DatasetStore:
    """Holds the active raw and cleaned datasets, schema, quality report, and cached filter options."""

    def __init__(self) -> None:
        self._lock = RLock()
        self.raw_df: Optional[pd.DataFrame] = None
        self.cleaned_df: Optional[pd.DataFrame] = None
        self.schema: Dict[str, Optional[str]] = {}
        self.cleaning_log: List[str] = []
        self.quality_report: Dict[str, Any] = {}
        self.filename: Optional[str] = None
        self.loaded_at: Optional[str] = None
        self._filter_options_cache: Optional[Dict[str, List[Any]]] = None

    @property
    def is_loaded(self) -> bool:
        with self._lock:
            return self.cleaned_df is not None and not self.cleaned_df.empty

    def load_from_path(self, file_path: Path, original_filename: Optional[str] = None) -> Dict[str, Any]:
        """Load, detect schema, clean, and cache a dataset from disk."""
        raw_df = load_file(file_path)
        schema = detect_schema(raw_df)
        cleaned_df, cleaning_log = clean_dataset(raw_df, schema)
        quality_report = inspect_quality(raw_df, cleaned_df, schema, cleaning_log)

        # Persist cleaned CSV (without internal _ helper columns) for export convenience
        export_cols = [c for c in cleaned_df.columns if not c.startswith("_")]
        cleaned_export_path = DATA_PROCESSED_DIR / "cleaned_dataset.csv"
        cleaned_df[export_cols].to_csv(cleaned_export_path, index=False)

        with self._lock:
            self.raw_df = raw_df
            self.cleaned_df = cleaned_df
            self.schema = schema
            self.cleaning_log = cleaning_log
            self.quality_report = quality_report
            self.filename = original_filename or file_path.name
            self.loaded_at = datetime.now(timezone.utc).isoformat()
            self._filter_options_cache = None

        return self.get_status()

    def auto_load_existing(self) -> None:
        """Load the most recent dataset in data/raw/ if one exists; otherwise remain empty."""
        candidates = [
            p for p in DATA_RAW_DIR.iterdir()
            if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS
        ]
        if not candidates:
            return
        latest = max(candidates, key=lambda p: p.stat().st_mtime)
        try:
            self.load_from_path(latest)
        except DatasetLoadError:
            # Leave store unloaded if existing file is invalid
            pass

    def get_status(self) -> Dict[str, Any]:
        """Return dataset readiness and high-level metadata."""
        with self._lock:
            if not self.is_loaded:
                return {
                    "loaded": False,
                    "filename": None,
                    "rows": 0,
                    "columns": 0,
                    "schema": {},
                    "message": "No dataset is currently loaded. Upload a CSV or Excel file to begin analysis.",
                }
            return {
                "loaded": True,
                "filename": self.filename,
                "loaded_at": self.loaded_at,
                "rows": int(len(self.cleaned_df)),
                "raw_rows": int(len(self.raw_df)),
                "columns": int(len(self.raw_df.columns)),
                "schema": {k: v for k, v in self.schema.items() if v is not None},
                "cleaning_log": self.cleaning_log,
            }

    def get_filter_options(self) -> Dict[str, List[Any]]:
        """Return unique sorted filter values for all available filter dimensions."""
        with self._lock:
            if not self.is_loaded:
                return {}
            if self._filter_options_cache is not None:
                return self._filter_options_cache

            df = self.cleaned_df
            options: Dict[str, List[Any]] = {}

            if "_year" in df.columns:
                years = sorted([int(y) for y in df["_year"].dropna().unique()])
                if years:
                    options["years"] = years

            if "_day_of_week" in df.columns:
                present_days = set(df["_day_of_week"].dropna().astype(str).unique())
                ordered = [d for d in DAY_ORDER if d in present_days]
                extras = sorted(present_days - set(DAY_ORDER))
                options["days_of_week"] = ordered + extras

            if "_time_period" in df.columns:
                period_order = ["Morning (06-11)", "Afternoon (12-16)", "Evening (17-20)", "Night (21-05)"]
                present = set(df["_time_period"].dropna().astype(str).unique())
                options["time_periods"] = [p for p in period_order if p in present]

            role_to_key = [
                ("location", "locations"),
                ("severity", "severities"),
                ("weather", "weathers"),
                ("road_condition", "road_conditions"),
                ("vehicle_type", "vehicle_types"),
            ]
            for role, key in role_to_key:
                col = self.schema.get(role)
                if col and col in df.columns:
                    vals = sorted([str(v) for v in df[col].dropna().unique()], key=lambda s: s.lower())
                    # Cap extreme high-cardinality dropdowns at top 200 by frequency for responsiveness
                    if len(vals) > 200:
                        vals = [str(v) for v in df[col].value_counts().head(200).index.tolist()]
                    if vals:
                        options[key] = [sanitize_value(v) for v in vals]

            self._filter_options_cache = options
            return options

    def apply_filters(self, filters: Dict[str, Optional[str]]) -> pd.DataFrame:
        """Return a filtered view of cleaned_df based on query parameters."""
        with self._lock:
            if not self.is_loaded:
                raise DatasetLoadError("No dataset is loaded.")
            df = self.cleaned_df

            mask = pd.Series(True, index=df.index)

            if filters.get("year") and "_year" in df.columns:
                try:
                    yr = int(filters["year"])
                    mask &= df["_year"] == yr
                except ValueError as exc:
                    raise ValueError(f"Invalid year filter: '{filters['year']}'.") from exc

            if filters.get("date_from") and "_parsed_date" in df.columns:
                dt_from = pd.to_datetime(filters["date_from"], errors="coerce")
                if pd.isna(dt_from):
                    raise ValueError(f"Invalid start date: '{filters['date_from']}'.")
                mask &= df["_parsed_date"] >= dt_from

            if filters.get("date_to") and "_parsed_date" in df.columns:
                dt_to = pd.to_datetime(filters["date_to"], errors="coerce")
                if pd.isna(dt_to):
                    raise ValueError(f"Invalid end date: '{filters['date_to']}'.")
                mask &= df["_parsed_date"] <= dt_to + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)

            if filters.get("day_of_week") and "_day_of_week" in df.columns:
                mask &= df["_day_of_week"].astype(str) == filters["day_of_week"]

            if filters.get("time_period") and "_time_period" in df.columns:
                mask &= df["_time_period"].astype(str) == filters["time_period"]

            role_filters = [
                ("location", "location"),
                ("severity", "severity"),
                ("weather", "weather"),
                ("road_condition", "road_condition"),
                ("vehicle_type", "vehicle_type"),
            ]
            for param, role in role_filters:
                val = filters.get(param)
                col = self.schema.get(role)
                if val and col and col in df.columns:
                    mask &= df[col].astype(str) == val

            return df[mask].copy()


# Global singleton store
dataset_store = DatasetStore()
