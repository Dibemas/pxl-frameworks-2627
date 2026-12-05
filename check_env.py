"""Check the Python environment for Labs 1-3.

Run:  uv run python check_env.py     (or: python check_env.py inside your venv)
Colab: !python check_env.py           (after !pip install -q -r requirements-colab.txt)
Ends with READY, or with a list of what is missing.
"""
import importlib
import importlib.util
import os
import platform
import sys
import time

PACKAGES = [
    ("pandas", "pandas"),
    ("numpy", "numpy"),
    ("pyarrow", "pyarrow"),
    ("matplotlib", "matplotlib"),
    ("seaborn", "seaborn"),
    ("sklearn", "scikit-learn"),
    ("xgboost", "xgboost"),
    ("shap", "shap"),
    ("torch", "torch"),
    ("onnx", "onnx"),
    ("onnxruntime", "onnxruntime"),
    ("jupyterlab", "jupyterlab"),
]

COLAB = "COLAB_RELEASE_TAG" in os.environ or importlib.util.find_spec("google.colab") is not None
if COLAB:  # Colab is its own notebook server and brings its own Python and package versions
    PACKAGES = [p for p in PACKAGES if p[0] != "jupyterlab"]

problems = []
broken = set()  # packages that failed to import: their model test is skipped


def ok(msg):
    print(f"  ok    {msg}")


HINTS = {
    "libomp": "XGBoost on macOS needs the OpenMP runtime, which pip cannot install. "
    "Run: brew install libomp   (no Homebrew? see https://brew.sh)",
    "libgomp": "XGBoost needs the OpenMP runtime. Debian/Ubuntu: sudo apt install libgomp1",
}


def short(exc):
    text = str(exc)
    for key, hint in HINTS.items():
        if key in text:
            return hint
    return text.strip().splitlines()[0] if text.strip() else type(exc).__name__


def fail(msg):
    if msg not in problems:
        print(f"  FAIL  {msg}")
        problems.append(msg)


print(f"Python {platform.python_version()} on {platform.system()} {platform.machine()}" + (" (Google Colab)" if COLAB else ""))
if COLAB:
    print("  note  On Colab the versions are Colab's own. Write them in your model card for Lab 4.")
elif sys.version_info[:2] != (3, 12):
    fail(f"Python 3.12 expected, found {platform.python_version()}")

print("\nPackages")
for module, dist in PACKAGES:
    try:
        mod = importlib.import_module(module)
        ok(f"{dist:<13} {getattr(mod, '__version__', '?')}")
    except Exception as exc:  # noqa: BLE001
        broken.add(dist)
        fail(f"{dist:<13} cannot be imported: {short(exc)}")

print("\nTiny models")
try:
    import numpy as np

    rng = np.random.default_rng(0)
    X = rng.normal(size=(500, 5)).astype("float32")
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
except Exception as exc:  # noqa: BLE001
    fail(f"numpy test data: {exc}")
    X = y = None


def trial(name, fn):
    if X is None or name in broken:
        print(f"  skip  {name}")
        return
    t0 = time.perf_counter()
    try:
        acc = fn()
        ok(f"{name:<13} accuracy {acc:.2f}  ({time.perf_counter() - t0:.1f} s)")
    except Exception as exc:  # noqa: BLE001
        fail(f"{name:<13} {short(exc)}")


def sklearn_model():
    from sklearn.linear_model import LogisticRegression

    return LogisticRegression().fit(X, y).score(X, y)


def xgboost_model():
    import xgboost as xgb

    m = xgb.XGBClassifier(n_estimators=20, max_depth=3, n_jobs=1).fit(X, y)
    return float((m.predict(X) == y).mean())


def torch_model():
    import torch

    if sys.platform == "darwin":
        # On macOS, XGBoost (Homebrew libomp) and torch (its own libomp) load two OpenMP
        # runtimes. Torch training after XGBoost training in the same process then hangs.
        # One torch thread avoids it and costs nothing for small tabular networks.
        torch.set_num_threads(1)
    torch.manual_seed(0)
    Xt, yt = torch.from_numpy(X), torch.from_numpy(y).float()
    net = torch.nn.Sequential(torch.nn.Linear(5, 8), torch.nn.ReLU(), torch.nn.Linear(8, 1))
    opt = torch.optim.Adam(net.parameters(), lr=0.05)
    for _ in range(100):
        opt.zero_grad()
        loss = torch.nn.functional.binary_cross_entropy_with_logits(net(Xt).squeeze(1), yt)
        loss.backward()
        opt.step()
    return float(((net(Xt).squeeze(1) > 0).float() == yt).float().mean())


trial("scikit-learn", sklearn_model)
trial("xgboost", xgboost_model)
trial("torch", torch_model)

print()
if problems:
    print("NOT READY. Fix these first:")
    for p in problems:
        print(f"  - {p}")
    sys.exit(1)
print("READY")
