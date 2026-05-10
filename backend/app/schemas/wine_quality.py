"""Request/response schemas for wine quality prediction (UCI-style features)."""

from pydantic import BaseModel, Field


class WineQualityPredictRequest(BaseModel):
    """Physicochemical inputs for red wine quality (no `quality` column — that is the target)."""

    fixed_acidity: float = Field(..., description="Fixed acidity (g/dm^3)")
    volatile_acidity: float = Field(..., description="Volatile acidity (g/dm^3)")
    citric_acid: float = Field(..., description="Citric acid (g/dm^3)")
    residual_sugar: float = Field(..., description="Residual sugar (g/dm^3)")
    chlorides: float = Field(..., description="Chlorides (g/dm^3)")
    free_sulfur_dioxide: float = Field(..., description="Free sulfur dioxide (mg/dm^3)")
    total_sulfur_dioxide: float = Field(..., description="Total sulfur dioxide (mg/dm^3)")
    density: float = Field(..., description="Density (g/cm^3)")
    ph: float = Field(..., description="pH")
    sulphates: float = Field(..., description="Sulphates (g/dm^3)")
    alcohol: float = Field(..., description="Alcohol (% vol.)")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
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
            ]
        }
    }


class WineQualityPredictResponse(BaseModel):
    """Prediction envelope; `quality` is a placeholder until the sklearn model is wired in."""

    quality: float = Field(..., description="Predicted sensory quality score (stub for now)")
    model_version: str = Field(..., description="Deployed model artifact version")
    detail: str = Field(..., description="Human-readable status")
