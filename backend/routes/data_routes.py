"""Data management routes: status, upload, quality, table pagination, filters, and export."""

import io
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from backend.analysis.insights import compute_insights
from backend.analysis.overview import compute_overview
from backend.config import ALLOWED_EXTENSIONS, DATA_RAW_DIR, MAX_UPLOAD_SIZE_MB
from backend.services.data_loader import DatasetLoadError
from backend.services.dataset_store import dataset_store
from backend.utils.helpers import paginate_dataframe
from ml.training import ml_registry

router = APIRouter(prefix="/api/data", tags=["data"])


def _extract_filters(
    year: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    location: Optional[str] = None,
    severity: Optional[str] = None,
    weather: Optional[str] = None,
    road_condition: Optional[str] = None,
    vehicle_type: Optional[str] = None,
    day_of_week: Optional[str] = None,
    time_period: Optional[str] = None,
) -> dict:
    return {
        "year": year,
        "date_from": date_from,
        "date_to": date_to,
        "location": location,
        "severity": severity,
        "weather": weather,
        "road_condition": road_condition,
        "vehicle_type": vehicle_type,
        "day_of_week": day_of_week,
        "time_period": time_period,
    }


@router.get("/status")
def get_dataset_status():
    """Return whether a dataset is loaded along with metadata and detected schema."""
    return dataset_store.get_status()


@router.get("/filters")
def get_filter_options():
    """Return available filter values for the loaded dataset."""
    if not dataset_store.is_loaded:
        return {"loaded": False, "options": {}}
    return {"loaded": True, "options": dataset_store.get_filter_options()}


@router.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):
    """Upload, validate, clean, and load a CSV or Excel dataset."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file was selected for upload.")

    safe_name = Path(file.filename).name
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Please upload a CSV (.csv) or Excel (.xlsx, .xls) file.",
        )

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="The uploaded file is empty (0 bytes).")
    if size_mb > MAX_UPLOAD_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds the {MAX_UPLOAD_SIZE_MB} MB upload limit ({size_mb:.1f} MB).",
        )

    dest_path = DATA_RAW_DIR / safe_name
    dest_path.write_bytes(contents)

    try:
        status = dataset_store.load_from_path(dest_path, original_filename=safe_name)
        ml_registry.clear()
    except DatasetLoadError as exc:
        if dest_path.exists():
            dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "status": status,
        "quality": dataset_store.quality_report,
    }


@router.get("/quality")
def get_data_quality():
    """Return transparent data quality metrics and cleaning log."""
    if not dataset_store.is_loaded:
        raise HTTPException(status_code=404, detail="No dataset is currently loaded.")
    return dataset_store.quality_report


@router.get("/table")
def get_data_table(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=5, le=200),
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
    columns: Optional[str] = None,
    year: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    location: Optional[str] = None,
    severity: Optional[str] = None,
    weather: Optional[str] = None,
    road_condition: Optional[str] = None,
    vehicle_type: Optional[str] = None,
    day_of_week: Optional[str] = None,
    time_period: Optional[str] = None,
):
    """Return paginated, searchable, sortable records from the filtered dataset."""
    if not dataset_store.is_loaded:
        raise HTTPException(status_code=404, detail="No dataset is currently loaded.")

    filters = _extract_filters(
        year=year, date_from=date_from, date_to=date_to, location=location,
        severity=severity, weather=weather, road_condition=road_condition,
        vehicle_type=vehicle_type, day_of_week=day_of_week, time_period=time_period,
    )
    try:
        filtered_df = dataset_store.apply_filters(filters)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    visible_cols = [c for c in filtered_df.columns if not c.startswith("_")]
    view_df = filtered_df[visible_cols]
    selected_cols = [c.strip() for c in columns.split(",") if c.strip()] if columns else None

    return paginate_dataframe(
        view_df,
        page=page,
        page_size=page_size,
        search=search,
        sort_by=sort_by,
        sort_dir=sort_dir,
        columns=selected_cols,
    )


@router.get("/export/cleaned")
def export_cleaned_csv():
    """Download the full cleaned dataset as CSV."""
    if not dataset_store.is_loaded:
        raise HTTPException(status_code=404, detail="No dataset is currently loaded.")

    df = dataset_store.cleaned_df
    export_cols = [c for c in df.columns if not c.startswith("_")]
    buf = io.StringIO()
    df[export_cols].to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=cleaned_traffic_accidents.csv"},
    )


@router.get("/export/filtered")
def export_filtered_csv(
    year: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    location: Optional[str] = None,
    severity: Optional[str] = None,
    weather: Optional[str] = None,
    road_condition: Optional[str] = None,
    vehicle_type: Optional[str] = None,
    day_of_week: Optional[str] = None,
    time_period: Optional[str] = None,
):
    """Download the currently filtered dataset as CSV."""
    if not dataset_store.is_loaded:
        raise HTTPException(status_code=404, detail="No dataset is currently loaded.")

    filters = _extract_filters(
        year=year, date_from=date_from, date_to=date_to, location=location,
        severity=severity, weather=weather, road_condition=road_condition,
        vehicle_type=vehicle_type, day_of_week=day_of_week, time_period=time_period,
    )
    try:
        df = dataset_store.apply_filters(filters)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    export_cols = [c for c in df.columns if not c.startswith("_")]
    buf = io.StringIO()
    df[export_cols].to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=filtered_traffic_accidents.csv"},
    )


@router.get("/export/summary")
def export_analysis_summary(
    year: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    location: Optional[str] = None,
    severity: Optional[str] = None,
    weather: Optional[str] = None,
    road_condition: Optional[str] = None,
    vehicle_type: Optional[str] = None,
    day_of_week: Optional[str] = None,
    time_period: Optional[str] = None,
):
    """Download a plain-language Markdown analytical summary report."""
    if not dataset_store.is_loaded:
        raise HTTPException(status_code=404, detail="No dataset is currently loaded.")

    filters = _extract_filters(
        year=year, date_from=date_from, date_to=date_to, location=location,
        severity=severity, weather=weather, road_condition=road_condition,
        vehicle_type=vehicle_type, day_of_week=day_of_week, time_period=time_period,
    )
    try:
        df = dataset_store.apply_filters(filters)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    overview = compute_overview(df, dataset_store.schema)
    insights = compute_insights(df, dataset_store.schema)
    quality = dataset_store.quality_report

    lines = [
        "# Traffic Accident Data Analysis & Insights — Summary Report",
        f"**Source Dataset:** {dataset_store.filename}",
        f"**Filtered Records:** {len(df):,} (of {quality.get('cleaned_rows', 0):,} cleaned rows)",
        f"**Data Quality Score:** {quality.get('quality_score', 'N/A')}% ({quality.get('score_formula', '')})",
        "",
        "## Key Metrics",
    ]
    kpis = overview.get("kpis", {})
    for k, v in kpis.items():
        label = k.replace("_", " ").title()
        lines.append(f"- **{label}:** {v if v is not None else 'Not available'}")

    lines.append("")
    lines.append("## Key Findings")
    for item in insights.get("insights", []):
        lines.append(f"- **{item['section']}:** {item['statement']}")

    lines.append("")
    lines.append("## Data Cleaning Operations")
    for entry in quality.get("cleaning_log", []):
        lines.append(f"- {entry}")

    content = "\n".join(lines)
    return StreamingResponse(
        iter([content]),
        media_type="text/markdown",
        headers={"Content-Disposition": "attachment; filename=traffic_accident_summary.md"},
    )
