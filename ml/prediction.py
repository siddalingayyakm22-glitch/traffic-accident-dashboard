"""Single-record severity prediction using the trained best model."""

from typing import Any, Dict

import numpy as np
import pandas as pd

from ml.training import ml_registry


def predict_severity(features: Dict[str, Any]) -> Dict[str, Any]:
    """Predict accident severity and class probabilities for a user-supplied feature dictionary."""
    if ml_registry.best_pipeline is None:
        raise ValueError("No trained model is available. Train the models first.")

    row: Dict[str, Any] = {}
    for col in ml_registry.numeric_features:
        raw_val = features.get(col)
        if raw_val is None or raw_val == "":
            row[col] = np.nan
        else:
            try:
                row[col] = float(raw_val)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid numeric value for '{col}': '{raw_val}'.") from exc

    for col in ml_registry.categorical_features:
        raw_val = features.get(col)
        row[col] = str(raw_val) if raw_val not in (None, "") else np.nan

    input_df = pd.DataFrame([row], columns=ml_registry.feature_columns)
    predicted_class = str(ml_registry.best_pipeline.predict(input_df)[0])

    probabilities = []
    if hasattr(ml_registry.best_pipeline, "predict_proba"):
        probs = ml_registry.best_pipeline.predict_proba(input_df)[0]
        classes = ml_registry.best_pipeline.classes_
        for cls_name, prob in sorted(zip(classes, probs), key=lambda p: float(p[1]), reverse=True):
            probabilities.append({
                "label": str(cls_name),
                "probability_pct": round(float(prob) * 100.0, 1),
            })

    return {
        "model_used": ml_registry.best_model_name,
        "predicted_severity": predicted_class,
        "probabilities": probabilities,
    }
