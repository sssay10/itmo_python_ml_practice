"""Placeholder wine-quality model until ``joblib`` artifact is added."""


def stub_wine_quality(features: dict) -> float:
    """Cheap deterministic score from physicochemical inputs (not trained ML)."""
    vals = [float(v) for v in features.values()]
    if not vals:
        return 0.0
    return round(sum(vals) / len(vals) / 25.0, 4)
