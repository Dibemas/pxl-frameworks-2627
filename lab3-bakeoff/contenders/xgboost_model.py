"""XGBoost: boosted trees, trained on the fraud labels.

Lab 4 loads it with xgboost.XGBClassifier().load_model("model.json") and calls
predict_proba(X)[:, 1] on the 29 raw features, so save() writes model.json.
"""
from pathlib import Path

import numpy as np
import pandas as pd

NAME = "XGBoost"
PACKAGES = ["xgboost"]


def fit(X_train: pd.DataFrame, y_train: pd.Series) -> object:
    raise NotImplementedError


def score(model, X: pd.DataFrame) -> np.ndarray:
    """Higher = more suspicious, shape (n,)."""
    raise NotImplementedError


def save(model, folder: Path) -> list[Path]:
    """Write folder / "model.json" and return [that path]."""
    raise NotImplementedError
