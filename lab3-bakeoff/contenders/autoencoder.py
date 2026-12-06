"""Autoencoder (PyTorch): learns what a normal transaction looks like and never sees a fraud label.

Build the same network as Kristof's 03-autoencoders notebook (github.com/kristofsl/pxl-demo):
inputs V1-V28 and Amount (29 features), log1p on Amount, a StandardScaler fitted on the
legitimate training transactions only, layers 29-20-8-20-29 with ReLU between them (about
1,500 parameters), trained on legitimate transactions only with MSE loss. The fraud score of a
transaction is its reconstruction error: the mean squared error of its row.

Lab 4 can only ship this as ONNX: save() writes model.onnx that takes the 29 raw features
(float32, columns in the order above) and returns the score, so log1p, scaling and the
reconstruction error must be inside the exported graph.
"""
from pathlib import Path

import numpy as np
import pandas as pd

NAME = "Autoencoder"
PACKAGES = ["torch"]


def fit(X_train: pd.DataFrame, y_train: pd.Series) -> object:
    raise NotImplementedError


def score(model, X: pd.DataFrame) -> np.ndarray:
    """Higher = more suspicious, shape (n,)."""
    raise NotImplementedError


def save(model, folder: Path) -> list[Path]:
    """Write folder / "model.onnx" and return [that path]."""
    raise NotImplementedError
