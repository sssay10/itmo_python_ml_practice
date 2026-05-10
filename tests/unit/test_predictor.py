"""Wine quality predictor: stub fallback and sklearn path."""

import pytest

from app.ml.predictor import (
    WINE_FEATURE_COLUMNS,
    predict_wine_quality,
    reset_pipeline_cache_for_tests,
)
from app.ml.stub import stub_wine_quality


@pytest.fixture(autouse=True)
def _reset_predictor_cache() -> None:
    reset_pipeline_cache_for_tests()
    yield
    reset_pipeline_cache_for_tests()


def _sample_payload() -> dict:
    return {
        "fixed_acidity": 7.4,
        "volatile_acidity": 0.7,
        "citric_acid": 0.0,
        "residual_sugar": 1.9,
        "chlorides": 0.076,
        "free_sulfur_dioxide": 11.0,
        "total_sulfur_dioxide": 34.0,
        "density": 0.9978,
        "ph": 3.51,
        "sulphates": 0.56,
        "alcohol": 9.4,
    }


def test_predict_falls_back_when_no_artifact(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setattr(
        "app.ml.predictor.resolved_artifact_path",
        lambda: tmp_path / "missing.joblib",
    )
    payload = _sample_payload()
    assert predict_wine_quality(payload) == stub_wine_quality(payload)


def test_predict_uses_pipeline_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePipe:
        def predict(self, df):  # noqa: ANN001
            assert list(df.columns) == list(WINE_FEATURE_COLUMNS)
            return [6.25]

    monkeypatch.setattr("app.ml.predictor._get_pipeline", lambda: FakePipe())
    assert predict_wine_quality(_sample_payload()) == 6.25
