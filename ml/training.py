"""Model training and comparison for accident severity prediction."""

from typing import Any, Dict, Optional

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from ml.evaluation import evaluate_model
from ml.preprocessing import check_ml_eligibility, prepare_train_test_data


class MLModelRegistry:
    """Caches the most recently trained best model and its feature metadata."""

    def __init__(self) -> None:
        self.best_pipeline: Optional[Pipeline] = None
        self.best_model_name: Optional[str] = None
        self.feature_columns: list[str] = []
        self.categorical_features: list[str] = []
        self.numeric_features: list[str] = []
        self.class_labels: list[str] = []
        self.last_results: Optional[Dict[str, Any]] = None

    def clear(self) -> None:
        self.best_pipeline = None
        self.best_model_name = None
        self.feature_columns = []
        self.categorical_features = []
        self.numeric_features = []
        self.class_labels = []
        self.last_results = None


ml_registry = MLModelRegistry()


def train_and_evaluate_models(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Train Logistic Regression, Decision Tree, and Random Forest, and return evaluation results."""
    eligibility = check_ml_eligibility(df, schema)
    if not eligibility["eligible"]:
        ml_registry.clear()
        return {"available": False, "message": eligibility["reason"]}

    X_train, X_test, y_train, y_test, preprocessor = prepare_train_test_data(df, eligibility)
    class_labels = sorted([str(c) for c in eligibility["classes"]])

    candidates = [
        (
            "Logistic Regression",
            LogisticRegression(max_iter=500, class_weight="balanced", random_state=42),
        ),
        (
            "Decision Tree",
            DecisionTreeClassifier(max_depth=8, min_samples_leaf=5, class_weight="balanced", random_state=42),
        ),
        (
            "Random Forest",
            RandomForestClassifier(
                n_estimators=100, max_depth=12, min_samples_leaf=3,
                class_weight="balanced", random_state=42, n_jobs=-1,
            ),
        ),
    ]

    results = []
    best_f1 = -1.0
    best_pipe = None
    best_name = None

    for name, clf in candidates:
        pipe = Pipeline([
            ("preprocessor", preprocessor),
            ("classifier", clf),
        ])
        pipe.fit(X_train, y_train)
        metrics = evaluate_model(name, pipe, X_test, y_test, class_labels)
        results.append(metrics)
        if metrics["f1_score"] > best_f1:
            best_f1 = metrics["f1_score"]
            best_pipe = pipe
            best_name = name

    ml_registry.best_pipeline = best_pipe
    ml_registry.best_model_name = best_name
    ml_registry.categorical_features = eligibility["categorical_features"]
    ml_registry.numeric_features = eligibility["numeric_features"]
    ml_registry.feature_columns = eligibility["categorical_features"] + eligibility["numeric_features"]
    ml_registry.class_labels = class_labels

    # Build feature input metadata for the interactive prediction form
    feature_inputs = []
    for col in eligibility["categorical_features"]:
        vals = sorted([str(v) for v in df[col].dropna().unique()])[:40]
        label = col.lstrip("_").replace("_", " ").title()
        feature_inputs.append({"name": col, "label": label, "type": "categorical", "options": vals})
    for col in eligibility["numeric_features"]:
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        label = col.lstrip("_").replace("_", " ").title()
        feature_inputs.append({
            "name": col,
            "label": label,
            "type": "numeric",
            "min": round(float(series.min()), 2) if not series.empty else 0,
            "max": round(float(series.max()), 2) if not series.empty else 100,
            "default": round(float(series.median()), 2) if not series.empty else 0,
        })

    payload = {
        "available": True,
        "target_column": eligibility["target_column"],
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "best_model": best_name,
        "models": results,
        "feature_inputs": feature_inputs,
    }
    ml_registry.last_results = payload
    return payload
