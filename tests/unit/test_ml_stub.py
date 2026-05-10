"""Tests for placeholder inference."""

from app.ml.stub import stub_wine_quality


def test_stub_empty_features() -> None:
    assert stub_wine_quality({}) == 0.0


def test_stub_typical_row() -> None:
    payload = {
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
    q = stub_wine_quality(payload)
    assert isinstance(q, float)
    # Грубая нормализация среднего по признакам / 25 — не шкала «качества» UCI.
    assert 0.1 < q < 2.0
