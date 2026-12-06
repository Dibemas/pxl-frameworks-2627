"""The floor: random scores. Any real model must beat this.

Its PR-AUC is about the fraud rate (0.008): that is what guessing scores.
"""
from pathlib import Path

import numpy as np
import pandas as pd

NAME = "Dummy"
PACKAGES = ["numpy"]


def fit(X_train: pd.DataFrame, y_train: pd.Series) -> object:
    return np.random.default_rng(42)


def score(model, X: pd.DataFrame) -> np.ndarray:
    return model.random(len(X))  # higher = more suspicious, one number per row


def save(model, folder: Path) -> list[Path]:
    return []  # nothing worth saving
