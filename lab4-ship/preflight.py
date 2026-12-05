"""Run this at 18:00, inside the container:  docker compose run --rm preflight

Imports every package in the image, prints versions and architecture, loads the fallback
model, scores the sample transactions and ends with READY.
"""
import importlib
import json
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGES = ["numpy", "pandas", "sklearn", "scipy", "joblib", "xgboost", "onnxruntime",
            "pyarrow", "fastapi", "uvicorn", "pydantic", "streamlit", "requests", "httpx"]

t0 = time.perf_counter()
problems = []
print(f"Python {platform.python_version()} · {platform.system()} {platform.machine()}")

for name in PACKAGES:
    try:
        mod = importlib.import_module(name)
        print(f"  ok    {name:<12} {getattr(mod, '__version__', '?')}")
    except Exception as exc:  # noqa: BLE001
        print(f"  FAIL  {name:<12} {exc}")
        problems.append(name)

try:
    import joblib
    import pandas as pd

    card = json.loads((HERE / "model" / "fallback_model_card.json").read_text())
    model = joblib.load(HERE / "model" / card["file"])
    rows = json.loads((HERE / "samples" / "transactions.json").read_text())["transactions"]
    X = pd.DataFrame(rows)[card["features"]]
    scores = model.predict_proba(X)[:, 1]
    flagged = int((scores >= card["threshold"]).sum())
    print(f"\nFallback model '{card['name']}' scored {len(rows)} sample transactions: {flagged} flagged as fraud")
except Exception as exc:  # noqa: BLE001
    print(f"\n  FAIL  fallback model: {type(exc).__name__}: {exc}")
    problems.append("fallback model")

print(f"({time.perf_counter() - t0:.1f} s)\n")
if problems:
    print("NOT READY: " + ", ".join(problems) + ". Tell the lecturer at the break.")
    sys.exit(1)
print("READY")
