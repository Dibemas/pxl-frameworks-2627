"""scikit-learn: logistic regression or random forest, trained on the fraud labels.

Lab 4 loads it with joblib.load and calls predict_proba(X)[:, 1] on the 29 raw features, so
save() writes model.joblib holding everything score() needs (a Pipeline if you scale first).
"""
from pathlib import Path

import numpy as np
import pandas as pd

NAME = "scikit-learn"
PACKAGES = ["scikit-learn"]


def fit(X_train: pd.DataFrame, y_train: pd.Series) -> object:
    raise NotImplementedError


def score(model, X: pd.DataFrame) -> np.ndarray:
    """Higher = more suspicious, shape (n,)."""
    raise NotImplementedError


def save(model, folder: Path) -> list[Path]:
    """Write folder / "model.joblib" and return [that path]."""
    raise NotImplementedError
