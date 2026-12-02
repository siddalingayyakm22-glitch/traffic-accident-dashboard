"""Pytest fixtures for isolated dataset and API testing."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app import app
from backend.services.dataset_store import dataset_store
from ml.training import ml_registry


@pytest.fixture()
def sample_csv_path(tmp_path):
    """Create a realistic temporary CSV dataset for automated testing."""
    rows = []
    locations = ["Downtown", "Highway 101", "Oak Avenue", "River Bridge", "Northgate"]
    severities = ["Minor", "Minor", "Minor", "Serious", "Fatal"]
    weathers = ["Clear", "Rain", "Fog", "Clear", "Snow"]
    roads = ["Dry", "Wet", "Wet", "Dry", "Icy"]
    vehicles = ["Sedan", "SUV", "Truck", "Motorcycle", "Bus"]
    genders = ["Male", "Female"]

    for i in range(80):
        loc = locations[i % len(locations)]
        sev = severities[i % len(severities)]
        rows.append({
            "Crash_Date": f"2024-0{(i % 6) + 1}-{(i % 27) + 1:02d} {(i * 3) % 24:02d}:15:00",
            "Location": loc,
            "Severity": sev,
            "Weather_Condition": weathers[i % len(weathers)],
            "Road_Condition": roads[i % len(roads)],
            "Vehicle_Type": vehicles[i % len(vehicles)],
            "Vehicles_Involved": (i % 3) + 1,
            "Driver_Age": 20 + (i % 45),
            "Driver_Gender": genders[i % 2],
            "Driver_Experience": 1 + (i % 25),
            "Speed_Limit": 30 + (i % 4) * 15,
            "Visibility": 10.0 - (i % 5) * 1.5,
            "Latitude": 37.77 + (i % 5) * 0.002,
            "Longitude": -122.41 - (i % 5) * 0.002,
        })

    # Add 2 exact duplicate rows to test duplicate detection
    rows.append(dict(rows[0]))
    rows.append(dict(rows[1]))

    df = pd.DataFrame(rows)
    path = tmp_path / "test_accidents.csv"
    df.to_csv(path, index=False)
    return path


@pytest.fixture()
def reset_store():
    """Ensure DatasetStore and MLModelRegistry are clean before and after each test."""
    dataset_store.raw_df = None
    dataset_store.cleaned_df = None
    dataset_store.schema = {}
    dataset_store.cleaning_log = []
    dataset_store.quality_report = {}
    dataset_store.filename = None
    dataset_store._filter_options_cache = None
    ml_registry.clear()
    yield
    dataset_store.raw_df = None
    dataset_store.cleaned_df = None
    dataset_store.schema = {}
    dataset_store.cleaning_log = []
    dataset_store.quality_report = {}
    dataset_store.filename = None
    dataset_store._filter_options_cache = None
    ml_registry.clear()

    from backend.config import DATA_PROCESSED_DIR, DATA_RAW_DIR
    for name in ("test_accidents.csv",):
        p = DATA_RAW_DIR / name
        if p.exists():
            p.unlink(missing_ok=True)
    cleaned_p = DATA_PROCESSED_DIR / "cleaned_dataset.csv"
    if cleaned_p.exists():
        cleaned_p.unlink(missing_ok=True)


@pytest.fixture()
def client(reset_store):
    with TestClient(app) as c:
        yield c
