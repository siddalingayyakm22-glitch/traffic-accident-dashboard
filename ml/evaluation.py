"""Model evaluation utilities: metrics, confusion matrix, and feature importance."""

from typing import Any, Dict, List

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.pipeline import Pipeline


def evaluate_model(
    model_name: str,
    pipeline: Pipeline,
    X_test,
    y_test,
    class_labels: List[str],
) -> Dict[str, Any]:
    """Compute classification metrics and confusion matrix on the held-out test set."""
    y_pred = pipeline.predict(X_test)

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
    rec = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))
    f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))
    cm = confusion_matrix(y_test, y_pred, labels=class_labels)

    feature_importance: List[Dict[str, Any]] = []
    clf = pipeline.named_steps.get("classifier")
    prep = pipeline.named_steps.get("preprocessor")
    if clf is not None and prep is not None and hasattr(clf, "feature_importances_"):
        try:
            feat_names = prep.get_feature_names_out()
            importances = clf.feature_importances_
            pairs = sorted(
                zip(feat_names, importances),
                key=lambda item: float(item[1]),
                reverse=True,
            )[:12]
            feature_importance = [
                {
                    "feature": str(name).replace("num__", "").replace("cat__", ""),
                    "importance": round(float(imp), 4),
                }
                for name, imp in pairs
            ]
        except Exception:
            feature_importance = []

    return {
        "model": model_name,
        "accuracy": round(acc * 100.0, 2),
        "precision": round(prec * 100.0, 2),
        "recall": round(rec * 100.0, 2),
        "f1_score": round(f1 * 100.0, 2),
        "confusion_matrix": {
            "labels": [str(c) for c in class_labels],
            "matrix": [[int(v) for v in row] for row in cm],
        },
        "feature_importance": feature_importance,
    }
