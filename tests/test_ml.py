"""Tests for ML eligibility, training, evaluation, and prediction."""

import pandas as pd

from backend.services.data_cleaner import clean_dataset
from backend.services.data_loader import detect_schema, load_file
from ml.prediction import predict_severity
from ml.preprocessing import check_ml_eligibility
from ml.training import ml_registry, train_and_evaluate_models


def test_ml_pipeline_trains_and_predicts(sample_csv_path):
    raw = load_file(sample_csv_path)
    schema = detect_schema(raw)
    df, _ = clean_dataset(raw, schema)

    elig = check_ml_eligibility(df, schema)
    assert elig["eligible"] is True

    res = train_and_evaluate_models(df, schema)
    assert res["available"] is True
    assert len(res["models"]) == 3
    assert res["best_model"] in {"Logistic Regression", "Decision Tree", "Random Forest"}

    sample_features = {
        f["name"]: (f["options"][0] if f["type"] == "categorical" else f["default"])
        for f in res["feature_inputs"]
    }
    pred = predict_severity(sample_features)
    assert pred["predicted_severity"] in elig["classes"]
    assert len(pred["probabilities"]) == len(elig["classes"])
    ml_registry.clear()


def test_ml_rejects_insufficient_dataset():
    tiny = pd.DataFrame({"Severity": ["Minor", "Fatal"], "Weather": ["Clear", "Rain"]})
    schema = detect_schema(tiny)
    elig = check_ml_eligibility(tiny, schema)
    assert elig["eligible"] is False
    assert "unavailable" in elig["reason"].lower()
