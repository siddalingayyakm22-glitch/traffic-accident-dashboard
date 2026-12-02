"""Analytical API routes for all dashboard sections."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from backend.analysis.conditions_analysis import compute_conditions_analysis
from backend.analysis.correlations import compute_correlations
from backend.analysis.hotspots import compute_hotspots
from backend.analysis.insights import compute_insights
from backend.analysis.location_analysis import compute_location_analysis
from backend.analysis.overview import compute_overview
from backend.analysis.severity_analysis import compute_severity_analysis
from backend.analysis.time_analysis import compute_time_analysis
from backend.analysis.vehicle_demographics import compute_demographics_analysis, compute_vehicle_analysis
from backend.services.dataset_store import dataset_store

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


def _get_filtered_df(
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
    if not dataset_store.is_loaded:
        raise HTTPException(status_code=404, detail="No dataset is currently loaded.")
    filters = {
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
    try:
        return dataset_store.apply_filters(filters)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/overview")
def overview_endpoint(df=Depends(_get_filtered_df)):
    res = compute_overview(df, dataset_store.schema)
    res["insights"] = compute_insights(df, dataset_store.schema).get("insights", [])
    return res


@router.get("/time")
def time_endpoint(df=Depends(_get_filtered_df)):
    return compute_time_analysis(df, dataset_store.schema)


@router.get("/location")
def location_endpoint(df=Depends(_get_filtered_df)):
    return compute_location_analysis(df, dataset_store.schema)


@router.get("/severity")
def severity_endpoint(df=Depends(_get_filtered_df)):
    return compute_severity_analysis(df, dataset_store.schema)


@router.get("/conditions")
def conditions_endpoint(df=Depends(_get_filtered_df)):
    return compute_conditions_analysis(df, dataset_store.schema)


@router.get("/vehicles")
def vehicles_endpoint(df=Depends(_get_filtered_df)):
    return compute_vehicle_analysis(df, dataset_store.schema)


@router.get("/demographics")
def demographics_endpoint(df=Depends(_get_filtered_df)):
    return compute_demographics_analysis(df, dataset_store.schema)


@router.get("/correlations")
def correlations_endpoint(df=Depends(_get_filtered_df)):
    return compute_correlations(df, dataset_store.schema)


@router.get("/hotspots")
def hotspots_endpoint(df=Depends(_get_filtered_df)):
    return compute_hotspots(df, dataset_store.schema)


@router.get("/insights")
def insights_endpoint(df=Depends(_get_filtered_df)):
    return compute_insights(df, dataset_store.schema)
