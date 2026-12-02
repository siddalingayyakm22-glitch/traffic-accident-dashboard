"""Machine learning API routes: eligibility check, model training, and severity prediction."""

from typing import Any, Dict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.services.dataset_store import dataset_store
from ml.prediction import predict_severity
from ml.preprocessing import check_ml_eligibility
from ml.training import ml_registry, train_and_evaluate_models

router = APIRouter(prefix="/api/ml", tags=["ml"])


class PredictionRequest(BaseModel):
    features: Dict[str, Any]


@router.get("/status")
def get_ml_status():
    """Check whether the active dataset supports ML severity prediction and return cached results if trained."""
    if not dataset_store.is_loaded:
        raise HTTPException(status_code=404, detail="No dataset is currently loaded.")

    eligibility = check_ml_eligibility(dataset_store.cleaned_df, dataset_store.schema)
    return {
        "eligibility": eligibility,
        "trained": ml_registry.last_results is not None,
        "results": ml_registry.last_results,
    }


@router.post("/train")
def train_ml_models():
    """Train and evaluate candidate classification models on the active dataset."""
    if not dataset_store.is_loaded:
        raise HTTPException(status_code=404, detail="No dataset is currently loaded.")

    results = train_and_evaluate_models(dataset_store.cleaned_df, dataset_store.schema)
    return results


@router.post("/predict")
def predict_single(req: PredictionRequest):
    """Predict accident severity for a user-provided feature vector."""
    if not dataset_store.is_loaded:
        raise HTTPException(status_code=404, detail="No dataset is currently loaded.")
    if ml_registry.best_pipeline is None:
        raise HTTPException(status_code=400, detail="Please train the models before running predictions.")

    try:
        return predict_severity(req.features)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
