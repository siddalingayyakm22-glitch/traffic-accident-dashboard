"""Tests for analytical modules, dynamic insights, and graceful missing-column behavior."""

import pandas as pd

from backend.analysis.conditions_analysis import compute_conditions_analysis
from backend.analysis.correlations import compute_correlations
from backend.analysis.hotspots import compute_hotspots
from backend.analysis.insights import compute_insights
from backend.analysis.location_analysis import compute_location_analysis
from backend.analysis.overview import compute_overview
from backend.analysis.severity_analysis import compute_severity_analysis
from backend.analysis.time_analysis import compute_time_analysis
from backend.analysis.vehicle_demographics import compute_demographics_analysis, compute_vehicle_analysis
from backend.services.data_cleaner import clean_dataset
from backend.services.data_loader import detect_schema, load_file


def test_all_analysis_modules_on_sample_data(sample_csv_path):
    raw = load_file(sample_csv_path)
    schema = detect_schema(raw)
    df, _ = clean_dataset(raw, schema)

    ov = compute_overview(df, schema)
    assert ov["empty"] is False
    assert ov["kpis"]["total_accidents"] == 80
    assert ov["kpis"]["fatal_accidents"] == 16
    assert ov["kpis"]["serious_accidents"] == 16
    assert ov["charts"]["trend"]["available"] is True

    tm = compute_time_analysis(df, schema)
    assert tm["available"] is True
    assert tm["heatmap"]["available"] is True

    loc = compute_location_analysis(df, schema)
    assert loc["available"] is True
    assert loc["map"]["available"] is True
    assert len(loc["map"]["points"]) == 80

    sev = compute_severity_analysis(df, schema)
    assert sev["available"] is True
    assert sev["by_weather"]["available"] is True

    cond = compute_conditions_analysis(df, schema)
    assert cond["available"] is True
    assert cond["road"]["vs_weather"]["available"] is True

    veh = compute_vehicle_analysis(df, schema)
    assert veh["available"] is True
    assert veh["ranking"]["available"] is True

    dem = compute_demographics_analysis(df, schema)
    assert dem["available"] is True
    assert dem["age_distribution"]["available"] is True

    corr = compute_correlations(df, schema)
    assert corr["available"] is True
    assert len(corr["matrix"]) >= 2

    hs = compute_hotspots(df, schema)
    assert hs["available"] is True
    assert "DBSCAN" in hs["method"]

    ins = compute_insights(df, schema)
    assert len(ins["insights"]) >= 4


def test_missing_columns_return_insufficient_data():
    minimal_df = pd.DataFrame({
        "Location": ["A", "B", "A", "C", "A", "B"],
        "Notes": ["x", "y", "z", "w", "v", "u"],
    })
    schema = detect_schema(minimal_df)
    cleaned, _ = clean_dataset(minimal_df, schema)

    dem = compute_demographics_analysis(cleaned, schema)
    assert dem["available"] is False
    assert "Insufficient data" in dem["message"]

    sev = compute_severity_analysis(cleaned, schema)
    assert sev["available"] is False

    hs = compute_hotspots(cleaned, schema)
    assert hs["available"] is True
    assert "Z-Score" in hs["method"]
