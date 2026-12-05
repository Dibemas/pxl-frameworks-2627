"""The fraud service. Run with: docker compose up

Your assistant writes /predict. Read CONTRACT.md.
"""
import platform

import sklearn
import xgboost
from fastapi import FastAPI

app = FastAPI(title="Fraud scoring service")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model": "none loaded",
        "versions": {
            "python": platform.python_version(),
            "sklearn": sklearn.__version__,
            "xgboost": xgboost.__version__,
        },
    }


# Your assistant writes /predict. Read CONTRACT.md.
