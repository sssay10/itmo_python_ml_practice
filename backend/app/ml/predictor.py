"""Load the trained sklearn pipeline (joblib) and predict wine quality."""

from __future__ import annotations

import logging
from pathlib import Path

import joblib
import pandas as pd

from app.core.config import settings
from app.ml.stub import stub_wine_quality

log = logging.getLogger(__name__)

WINE_FEATURE_COLUMNS: tuple[str, ...] = (
    "fixed_acidity",
    "volatile_acidity",
    "citric_acid",
    "residual_sugar",
    "chlorides",
    "free_sulfur_dioxide",
    "total_sulfur_dioxide",
    "density",
    "ph",
    "sulphates",
    "alcohol",
)

_pipeline_loaded: object | bool | None = None  # False = missing load or failed; else fitted pipeline


def _backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


def resolved_artifact_path() -> Path:
    raw = settings.model_artifact_path
    if raw:
        p = Path(raw)
        return p if p.is_absolute() else _backend_root() / p
    return Path(__file__).resolve().parent / "artifacts" / "wine_quality_model.joblib"


def _get_pipeline() -> object | None:
    global _pipeline_loaded

    if _pipeline_loaded is False:
        return None
    if _pipeline_loaded is not None:
        return _pipeline_loaded

    path = resolved_artifact_path()
    if not path.is_file():
        log.info("Wine model artifact not found at %s — using stub predictor", path)
        _pipeline_loaded = False
        return None

    try:
        _pipeline_loaded = joblib.load(path)
    except Exception:
        log.exception("Failed to load wine model from %s — using stub", path)
        _pipeline_loaded = False
        return None

    log.info("Loaded wine quality pipeline from %s", path)
    return _pipeline_loaded


def reset_pipeline_cache_for_tests() -> None:
    """Clear lazy loader state (unit tests only)."""
    global _pipeline_loaded
    _pipeline_loaded = None


def predict_wine_quality(features: dict) -> float:
    """
    Run sklearn pipeline if ``wine_quality_model.joblib`` exists; otherwise stub.

    ``features`` keys must match :data:`WINE_FEATURE_COLUMNS` (API already validates).
    """
    pipe = _get_pipeline()
    if pipe is None:
        return stub_wine_quality(features)

    row = {c: features[c] for c in WINE_FEATURE_COLUMNS}
    df = pd.DataFrame([row])
    try:
        y_hat = pipe.predict(df)
        return float(y_hat[0])
    except Exception:
        log.exception("Model predict failed — using stub")
        return stub_wine_quality(features)
