# The API contract

Every team's service meets this contract, so any team can test any other team's service with the same `check.py`.
`check.py` tests the contract, not the quality of your model.

## Features

29 numbers per transaction, names exactly as in `data/creditcard-subset.parquet`:

```
V1, V2, …, V28, Amount
```

There is no `Time` column, and the label `Class` is never sent.

## `GET /health`

Response `200`:

```json
{
  "status": "ok",
  "model": "fallback-logreg",
  "versions": {"python": "3.12.13", "sklearn": "1.9.1", "xgboost": "3.4.1"}
}
```

- `status`: always `"ok"` when the service runs.
- `model`: the `name` from `model/model_card.json`, or `"none loaded"`.
- `versions`: the versions **running in the container**, as strings. Extra keys are allowed.

## `POST /predict`

Request: 1 to 1,000 transactions.

```json
{
  "transactions": [
    {"V1": -1.36, "V2": -0.07, "…": "…", "V28": -0.02, "Amount": 149.62}
  ]
}
```

Response `200`, one prediction per transaction, **in the same order as the input**:

```json
{
  "model": "fallback-logreg",
  "threshold": 0.87783,
  "predictions": [
    {"fraud_score": 0.0213, "is_fraud": false}
  ]
}
```

- `fraud_score`: a number; higher means more suspicious. It does not have to be a probability (an autoencoder's reconstruction error is fine).
- `threshold`: the number from your model card.
- `is_fraud`: `true` exactly when `fraud_score >= threshold`.

## Invalid input

Respond with `422` and a readable message (FastAPI's `{"detail": …}` is fine), never `500`, when:

- a feature is missing,
- a feature is not a number (for example `"V1": "abc"`),
- `transactions` is empty or holds more than 1,000 rows.

Extra fields in a transaction may be ignored.

## The model files

Everything the API loads lives in `model/`. The API reads `model/model_card.json` to decide what to load:

```json
{
  "name": "team-7-xgboost",
  "file": "model.json",
  "format": "xgboost-json",
  "features": ["V1", "V2", "…", "V28", "Amount"],
  "threshold": 0.42,
  "trained_on": "what data, which split",
  "versions": {"python": "3.12.13", "sklearn": "1.9.1", "xgboost": "3.4.1"}
}
```

| `format` | Saved with | Loaded with |
|---|---|---|
| `joblib` | `joblib.dump(model, "model/model.joblib")` (scikit-learn) | `joblib.load` |
| `xgboost-json` | `model.save_model("model/model.json")` | `xgboost.XGBClassifier().load_model` |
| `onnx` | `torch.onnx.export(…)` (PyTorch, e.g. an autoencoder) | `onnxruntime.InferenceSession` |

`versions` records what you **trained** with; `/health` reports what the container **runs**.
The image has no PyTorch, so a PyTorch model must be exported to ONNX.
