"""Tests for data loading, schema detection, cleaning, and quality inspection."""

import pytest

from backend.services.data_cleaner import clean_dataset, inspect_quality
from backend.services.data_loader import DatasetLoadError, detect_schema, load_file


def test_load_valid_csv_and_detect_schema(sample_csv_path):
    df = load_file(sample_csv_path)
    assert len(df) == 82
    schema = detect_schema(df)
    assert schema["date"] == "Crash_Date"
    assert schema["location"] == "Location"
    assert schema["severity"] == "Severity"
    assert schema["weather"] == "Weather_Condition"
    assert schema["road_condition"] == "Road_Condition"
    assert schema["latitude"] == "Latitude"
    assert schema["longitude"] == "Longitude"


def test_clean_dataset_removes_duplicates_and_extracts_time(sample_csv_path):
    raw_df = load_file(sample_csv_path)
    schema = detect_schema(raw_df)
    cleaned_df, log = clean_dataset(raw_df, schema)

    assert len(cleaned_df) == 80
    assert "_year" in cleaned_df.columns
    assert "_hour" in cleaned_df.columns
    assert "_time_period" in cleaned_df.columns
    assert any("Removed 2 exact duplicate" in entry for entry in log)

    quality = inspect_quality(raw_df, cleaned_df, schema, log)
    assert quality["raw_rows"] == 82
    assert quality["cleaned_rows"] == 80
    assert quality["duplicate_rows"] == 2
    assert 0 <= quality["quality_score"] <= 100


def test_empty_file_raises_dataset_load_error(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(DatasetLoadError, match="empty"):
        load_file(empty)


def test_unsupported_extension_raises_error(tmp_path):
    txt = tmp_path / "notes.txt"
    txt.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(DatasetLoadError, match="Unsupported file format"):
        load_file(txt)
