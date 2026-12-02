"""Feature selection, eligibility checks, and scikit-learn preprocessing pipeline."""

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

CANDIDATE_CATEGORICAL = ["weather", "road_condition", "vehicle_type", "location", "driver_gender"]
CANDIDATE_NUMERIC = ["driver_age", "driver_experience", "speed", "visibility", "vehicles_involved", "traffic_volume"]


def check_ml_eligibility(df: pd.DataFrame, schema: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Verify whether the active dataset is suitable for severity classification."""
    sev_col = schema.get("severity")
    if not sev_col or sev_col not in df.columns:
        return {
            "eligible": False,
            "reason": "ML prediction is unavailable because no accident severity column was detected in the dataset.",
        }

    valid = df.dropna(subset=[sev_col]).copy()
    if len(valid) < 50:
        return {
            "eligible": False,
            "reason": f"ML prediction is unavailable: at least 50 labeled rows are required (found {len(valid)}).",
        }

    class_counts = valid[sev_col].astype(str).value_counts()
    valid_classes = class_counts[class_counts >= 5]
    if len(valid_classes) < 2:
        return {
            "eligible": False,
            "reason": "ML prediction is unavailable: at least 2 severity classes with 5+ records each are required.",
        }

    cat_features: List[str] = []
    num_features: List[str] = []

    for role in CANDIDATE_CATEGORICAL:
        col = schema.get(role)
        if col and col in valid.columns and valid[col].notna().sum() >= 10:
            cat_features.append(col)

    if "_day_of_week" in valid.columns and valid["_day_of_week"].notna().sum() >= 10:
        cat_features.append("_day_of_week")

    for role in CANDIDATE_NUMERIC:
        col = schema.get(role)
        if col and col in valid.columns and pd.to_numeric(valid[col], errors="coerce").notna().sum() >= 10:
            num_features.append(col)

    if "_hour" in valid.columns and valid["_hour"].notna().sum() >= 10:
        num_features.append("_hour")

    if len(cat_features) + len(num_features) < 2:
        return {
            "eligible": False,
            "reason": "ML prediction is unavailable: fewer than 2 predictive feature columns are available.",
        }

    return {
        "eligible": True,
        "target_column": sev_col,
        "categorical_features": cat_features,
        "numeric_features": num_features,
        "classes": valid_classes.index.tolist(),
        "sample_count": int(valid[valid[sev_col].astype(str).isin(valid_classes.index)].shape[0]),
    }


def prepare_train_test_data(
    df: pd.DataFrame,
    eligibility: Dict[str, Any],
    test_size: float = 0.2,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, ColumnTransformer]:
    """Split dataset into stratified train/test sets and build a ColumnTransformer."""
    target_col = eligibility["target_column"]
    cat_cols = eligibility["categorical_features"]
    num_cols = eligibility["numeric_features"]
    allowed_classes = set(eligibility["classes"])

    work = df.dropna(subset=[target_col]).copy()
    work[target_col] = work[target_col].astype(str)
    work = work[work[target_col].isin(allowed_classes)].copy()

    # Cap dataset size at 25,000 rows for interactive training responsiveness
    if len(work) > 25000:
        work = work.sample(n=25000, random_state=random_state)

    for col in num_cols:
        work[col] = pd.to_numeric(work[col], errors="coerce")
    for col in cat_cols:
        work[col] = work[col].astype(object).where(work[col].notna(), np.nan)

    X = work[cat_cols + num_cols]
    y = work[target_col]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    transformers = []
    if num_cols:
        num_pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ])
        transformers.append(("num", num_pipe, num_cols))

    if cat_cols:
        cat_pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", max_categories=20, sparse_output=False)),
        ])
        transformers.append(("cat", cat_pipe, cat_cols))

    preprocessor = ColumnTransformer(transformers=transformers, remainder="drop")
    return X_train, X_test, y_train, y_test, preprocessor
