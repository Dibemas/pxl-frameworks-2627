"""Lab 3 harness: judges every contender the same way.

In a notebook:
    import harness
    from contenders import dummy
    results = harness.run([dummy, my_xgboost], quick=False)
    harness.export_for_lab4(results, "XGBoost", team="team-7")

From a terminal (in lab3-bakeoff/):
    python harness.py dummy xgboost_model       # contenders/<name>.py
    python harness.py --all --quick

A contender is anything with NAME, PACKAGES, fit, score and save (see contenders/dummy.py),
or harness.contender(name=..., packages=[...], fit=..., score=..., save=...) in a notebook cell.
You do not need to change this file.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib
import json
import os
import platform
import re
import shutil
import sys
import tempfile
import time
import traceback
import types
import zipfile
from importlib import metadata
from pathlib import Path

# A Windows console cannot print every character libraries print (torch's ONNX export prints emoji).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError):
        pass

# CPU only, also on a GPU runtime: fair comparison, and Lab 4 serves on CPU.
os.environ["CUDA_VISIBLE_DEVICES"] = ""

# macOS only: XGBoost (Homebrew's OpenMP) and PyTorch (its own OpenMP) in one process crash or hang
# unless XGBoost is loaded first and torch runs on one thread (see _setup_torch).
if sys.platform == "darwin":
    if "torch" in sys.modules and "xgboost" not in sys.modules:
        print("WARNING (macOS): torch was imported before XGBoost. XGBoost may crash with "
              "'OMP: Error #179'. Restart the kernel and import harness before anything else.")
    try:
        import xgboost  # noqa: F401
    except ImportError:
        pass

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedKFold, train_test_split

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "creditcard-subset.parquet"
RESULTS = HERE / "results"
LABEL = "Class"
FEATURES = [f"V{i}" for i in range(1, 29)] + ["Amount"]
SEED = 42
FPR_BUDGET = 0.005  # 50 false alarms per 10,000 legitimate transactions
LAB4_IMAGE = {"python": "3.12", "sklearn": "1.9.1", "xgboost": "3.4.1"}  # what Lab 4's container runs
ROWS = [
    "PR-AUC, cross-validated",
    "Recall at 50 false alarms per 10,000",
    "Training time",
    "Prediction time per 1,000 rows",
    "Saved model size",
    "Install size of the dependencies",
]
IN_COLAB = "COLAB_RELEASE_TAG" in os.environ or "google.colab" in sys.modules


# --- contenders ---------------------------------------------------------------------------------
def contender(name, packages, fit, score, save=None):
    """Define a contender in a notebook cell instead of a file."""
    def no_save(model, folder):
        raise NotImplementedError
    return types.SimpleNamespace(NAME=name, PACKAGES=list(packages), fit=fit, score=score, save=save or no_save)


def _load(c):
    if isinstance(c, str):
        c = importlib.import_module(f"contenders.{c.removesuffix('.py')}")
    missing = [a for a in ("NAME", "PACKAGES", "fit", "score", "save") if not hasattr(c, a)]
    if missing:
        raise TypeError(f"{c!r} is not a contender: it has no {', '.join(missing)}")
    return c


# --- the machine --------------------------------------------------------------------------------
def _ram_gb():
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
    except (ValueError, OSError, AttributeError):
        try:
            import psutil
            return psutil.virtual_memory().total / 1e9
        except ImportError:
            return float("nan")


def _setup_torch():
    """Fixed torch threads. On macOS 1 thread: XGBoost and torch bring two OpenMP runtimes that
    can deadlock in one process. Returns a description for the machine line."""
    try:
        import torch
    except ImportError:
        return "torch not installed"
    n = 1 if sys.platform == "darwin" else min(4, os.cpu_count() or 1)
    torch.set_num_threads(n)
    return f"torch {torch.__version__} on CPU, {n} thread{'s' * (n > 1)}"


def machine():
    where = "Google Colab" if IN_COLAB else "local"
    versions = []
    for mod, label in (("sklearn", "scikit-learn"), ("xgboost", "xgboost")):
        try:
            versions.append(f"{label} {importlib.import_module(mod).__version__}")
        except ImportError:
            pass
    return (f"{where} · {platform.system()} {platform.machine()} · {os.cpu_count()} CPUs · "
            f"{_ram_gb():.0f} GB RAM · GPU hidden · Python {platform.python_version()} · "
            + " · ".join(versions + [_setup_torch()]))


# --- install size -------------------------------------------------------------------------------
def _canon(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def _requirements(dist):
    try:
        from packaging.requirements import Requirement
    except ImportError:
        Requirement = None
    for r in dist.requires or []:
        if Requirement:
            req = Requirement(r)
            if req.marker and not req.marker.evaluate({"extra": ""}):
                continue
            yield req.name
        elif "extra ==" not in r:
            yield re.match(r"[A-Za-z0-9_.\-]+", r).group(0)


def _dist_size(dist):
    total = 0
    for f in dist.files or []:
        try:
            total += Path(dist.locate_file(f)).stat().st_size
        except OSError:
            pass
    return total


_SIZE_CACHE = {}


def install_size(packages):
    """Bytes on disk of `packages` and everything they need, each package counted once.
    Returns (total, [(package, bytes), ...] largest first, [not found])."""
    sizes, missing, todo = {}, [], [_canon(p) for p in packages]
    while todo:
        name = todo.pop()
        if name in sizes or name in missing:
            continue
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            # Same module, other package name? (xgboost is installed as xgboost-cpu on Windows and Linux)
            alias = [_canon(d) for d in metadata.packages_distributions().get(name.replace("-", "_"), [])]
            if alias and alias[0] != name:
                todo.append(alias[0])
            else:
                missing.append(name)
            continue
        if name not in _SIZE_CACHE:
            _SIZE_CACHE[name] = _dist_size(dist)
        sizes[name] = _SIZE_CACHE[name]
        todo += [_canon(r) for r in _requirements(dist)]
    return sum(sizes.values()), sorted(sizes.items(), key=lambda kv: -kv[1]), missing


# --- helpers ------------------------------------------------------------------------------------
def load_data(quick=False):
    df = pd.read_parquet(DATA)
    if quick:
        df, _ = train_test_split(df, train_size=0.5, stratify=df[LABEL], random_state=SEED)
    return df.drop(columns=LABEL), df[LABEL]


def threshold_at_budget(scores, y):
    """Score at which FPR_BUDGET of the legitimate transactions are flagged (is_fraud: score >= it)."""
    return float(np.quantile(np.asarray(scores)[np.asarray(y) == 0], 1 - FPR_BUDGET))


def _as_scores(s, n):
    s = np.asarray(s, dtype=float).reshape(-1)
    if len(s) != n:
        raise ValueError(f"score() returned {len(s)} numbers for {n} rows: it must return one number per row")
    if not np.isfinite(s).all():
        raise ValueError("score() returned NaN or infinite values")
    return s


def _human_bytes(b):
    for unit in ("B", "kB", "MB", "GB"):
        if b < 1000 or unit == "GB":
            return f"{b:.0f} {unit}" if unit == "B" else f"{b:.1f} {unit}"
        b /= 1000


def _human_seconds(s):
    if s < 0.001:
        return f"{s * 1e6:.0f} µs"
    return f"{s * 1000:.1f} ms" if s < 1 else f"{s:.1f} s"


def _slug(name):
    return re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-").lower() or "model"


def _files_size(paths):
    total = 0
    for p in map(Path, paths or []):
        total += sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else p.stat().st_size
    return total


# --- one contender ------------------------------------------------------------------------------
def _evaluate(c, X, y, folds, quick):
    r = {"name": c.NAME, "packages": list(c.PACKAGES), "status": "ok"}
    pr, rec, fit_s = [], [], []
    k = folds.get_n_splits()
    try:
        for i, (tr, te) in enumerate(folds.split(X, y), 1):
            t = t_start = time.perf_counter()
            model = c.fit(X.iloc[tr].reset_index(drop=True), y.iloc[tr].reset_index(drop=True))
            fit_s.append(time.perf_counter() - t)
            X_te, y_te = X.iloc[te].reset_index(drop=True), y.iloc[te].to_numpy()
            s = _as_scores(c.score(model, X_te), len(te))
            pr.append(average_precision_score(y_te, s))
            rec.append(float(np.mean(s[y_te == 1] >= threshold_at_budget(s, y_te))))
            print(f"  {c.NAME}: fold {i}/{k} · fit {_human_seconds(fit_s[-1])} · PR-AUC {pr[-1]:.3f}", flush=True)
            if i == 1 and k > 1 and time.perf_counter() - t_start > 30:
                eta = (time.perf_counter() - t_start) * (k - 1)
                print(f"  {c.NAME}: about {eta / 60:.0f} more minute{'s' * (eta >= 90)} for this contender"
                      + ("" if quick else " (quick=True takes about a quarter of that)"), flush=True)
    except NotImplementedError:
        print(f"  {c.NAME}: not implemented", flush=True)
        r["status"] = "not implemented"
        return r
    except Exception as e:  # never let one contender stop the bake-off
        print(f"  {c.NAME}: ERROR in fold {len(fit_s) + 1}: {type(e).__name__}: {e}", flush=True)
        traceback.print_exc(limit=3)
        r["status"] = f"error: {type(e).__name__}"
        return r

    # Prediction time: median of 5 calls on 1,000 held-out rows of the last fold.
    X_1k = X_te.iloc[:1000]
    times = []
    for _ in range(5):
        t = time.perf_counter()
        c.score(model, X_1k)
        times.append(time.perf_counter() - t)
    r.update(pr_auc=np.mean(pr), pr_auc_sd=np.std(pr), recall=np.mean(rec), recall_sd=np.std(rec),
             fit_s=np.mean(fit_s), predict_1k_s=float(np.median(times)) * 1000 / len(X_1k))

    # The last fold's model is what gets saved (and what Lab 4 can ship), with its own threshold.
    r["model"], r["threshold"] = model, threshold_at_budget(s, y_te)
    r["holdout"] = (X_te, s)
    r["quick"] = quick
    folder = RESULTS / "models" / _slug(c.NAME)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    try:
        files = c.save(model, folder)
        r["files"] = [Path(f) for f in (files or [])]
        r["size"] = _files_size(r["files"])
    except NotImplementedError:
        r["files"], r["size"] = None, None
    except Exception as e:
        print(f"  {c.NAME}: ERROR in save(): {type(e).__name__}: {e}", flush=True)
        r["files"], r["size"] = None, None
        r["save_error"] = f"{type(e).__name__}: {e}"

    total, top, missing = install_size(c.PACKAGES)
    r.update(install=total, install_top=top[:3], install_n=len(top), install_missing=missing)
    return r


# --- the run ------------------------------------------------------------------------------------
class Results:
    """What harness.run returns. `results.table` is the scorecard as a DataFrame."""

    def __init__(self, rows, machine_line, quick, stamp):
        self.rows, self.machine, self.quick, self.stamp = rows, machine_line, quick, stamp

    def __getitem__(self, name):
        for r in self.rows:
            if r["name"] == name:
                return r
        raise KeyError(f"No contender named {name!r}. Names: {', '.join(r['name'] for r in self.rows)}")

    @property
    def table(self):
        cols = {}
        for r in self.rows:
            if r["status"] != "ok":
                cols[r["name"]] = [r["status"]] * len(ROWS)
                continue
            cols[r["name"]] = [
                f"{r['pr_auc']:.3f} ± {r['pr_auc_sd']:.3f}",
                f"{r['recall']:.2f} ± {r['recall_sd']:.2f}",
                _human_seconds(r["fit_s"]),
                _human_seconds(r["predict_1k_s"]),
                "save() not implemented" if r["size"] is None else _human_bytes(r["size"]),
                (f"{_human_bytes(r['install'])} ({r['install_n']} package{'s' * (r['install_n'] != 1)})"
                 if r["install_n"] else f"unknown ({', '.join(r['install_missing'])} not installed)"),
            ]
        return pd.DataFrame(cols, index=pd.Index(ROWS, name="Scorecard"))

    def markdown(self):
        t = self.table
        lines = ["| | " + " | ".join(t.columns) + " |", "|---|" + "---|" * len(t.columns)]
        lines += [f"| {row} | " + " | ".join(t.loc[row]) + " |" for row in t.index]
        lines += ["", f"Machine: {self.machine}",
                  f"Run: {'quick (3 folds, 50% of the data)' if self.quick else '5 folds, all data'} · {self.stamp}"]
        for r in self.rows:
            if r["status"] == "ok":
                top = ", ".join(f"{p} {_human_bytes(b)}" for p, b in r["install_top"])
                note = f" (not installed: {', '.join(r['install_missing'])})" if r["install_missing"] else ""
                lines.append(f"Largest packages for {r['name']}: {top}{note}")
        return "\n".join(lines)

    def _repr_markdown_(self):
        return self.markdown()

    def __repr__(self):
        return self.markdown()


def run(contenders, quick=False):
    """Cross-validate every contender the same way and print the scorecard."""
    contenders = [_load(c) for c in contenders]
    names = [c.NAME for c in contenders]
    if len(set(names)) != len(names):
        raise ValueError(f"Two contenders share a NAME: {names}")
    machine_line = machine()
    X, y = load_data(quick)
    k = 3 if quick else 5
    folds = StratifiedKFold(n_splits=k, shuffle=True, random_state=SEED)
    print(f"{len(X):,} transactions, {int(y.sum())} fraud ({y.mean():.2%}) · {k}-fold stratified CV · seed {SEED}")
    print(f"Machine: {machine_line}\n", flush=True)
    t0 = time.perf_counter()
    rows = [_evaluate(c, X, y, folds, quick) for c in contenders]
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    res = Results(rows, machine_line, quick, stamp)

    RESULTS.mkdir(exist_ok=True)
    md = res.markdown() + f"\nTotal run time: {time.perf_counter() - t0:.0f} s\n"
    (RESULTS / f"scorecard_{dt.datetime.now():%Y%m%d_%H%M%S}.md").write_text(md)
    csv = RESULTS / "results.csv"
    flat = pd.DataFrame([{k: v for k, v in r.items()
                          if k in ("name", "status", "pr_auc", "pr_auc_sd", "recall", "recall_sd", "fit_s",
                                   "predict_1k_s", "size", "install")} for r in rows])
    flat.insert(0, "run", stamp)
    flat.insert(1, "quick", quick)
    flat["machine"] = machine_line
    flat.to_csv(csv, mode="a", header=not csv.exists(), index=False)
    print("\n" + md)
    return res


# --- Lab 4 ----------------------------------------------------------------------------------------
FORMATS = {".joblib": "joblib", ".json": "xgboost-json", ".onnx": "onnx"}


def _lab4_score(path, fmt, X):
    """Score X exactly the way Lab 4's service does: from the saved file alone."""
    if fmt == "joblib":
        import joblib
        m = joblib.load(path)
        return m.predict_proba(X)[:, 1] if hasattr(m, "predict_proba") else m.decision_function(X)
    if fmt == "xgboost-json":
        import xgboost
        m = xgboost.XGBClassifier()
        m.load_model(path)
        return m.predict_proba(X)[:, 1]
    import onnxruntime as ort
    sess = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    out = sess.run(None, {sess.get_inputs()[0].name: X.to_numpy(dtype=np.float32)})[0]
    return np.asarray(out).reshape(len(X), -1)[:, -1]


def _versions():
    v = {"python": platform.python_version()}
    for mod, key in (("sklearn", "sklearn"), ("xgboost", "xgboost"), ("torch", "torch"),
                     ("onnx", "onnx"), ("numpy", "numpy"), ("joblib", "joblib")):
        if mod in sys.modules or key in ("sklearn", "numpy"):
            try:
                v[key] = importlib.import_module(mod).__version__
            except ImportError:
                pass
    return v


def export_for_lab4(results, name, team="team"):
    """Turn one contender's saved model into a Lab 4 model/ folder: the file, model_card.json, a zip.

    Checks that the saved file alone gives the same scores as your notebook, because that is all
    Lab 4's service has. In Colab the zip is downloaded; locally it is in results/."""
    r = results[name]
    if r["status"] != "ok":
        raise RuntimeError(f"{name}: {r['status']}. Only a contender with a full scorecard can be shipped.")
    if not r.get("files"):
        raise RuntimeError(f"{name}: save() wrote no files. {r.get('save_error', 'Implement save() first.')}")
    models = [f for f in r["files"] if f.suffix in FORMATS]
    if len(models) != 1:
        raise RuntimeError(f"{name}: save() must write exactly one model file ending in .joblib, .json or .onnx "
                           f"(found: {[f.name for f in r['files']]})")
    src, fmt = models[0], FORMATS[models[0].suffix]
    extra = [f for f in r["files"] if f != src]
    if extra:
        print(f"Note: Lab 4 loads only {src.name}; it ignores {', '.join(f.name for f in extra)}. "
              "Everything the model needs must be inside that one file.")

    X_te, s_notebook = r["holdout"]
    X_chk = X_te.iloc[:1000]
    try:
        s_file = np.asarray(_lab4_score(src, fmt, X_chk), dtype=float).reshape(-1)
    except Exception as e:
        raise RuntimeError(f"Lab 4 could not score with {src.name} ({fmt}): {type(e).__name__}: {e}") from e
    diff = np.abs(s_file - s_notebook[:1000])
    tol = 1e-4 + 1e-3 * np.abs(s_notebook[:1000])
    if s_file.shape != (len(X_chk),) or not (diff <= tol).all():
        raise RuntimeError(
            f"{src.name} gives different scores than score() in your notebook (largest difference "
            f"{diff.max():.3g}). Lab 4 computes the score from this file alone, so every step of score() "
            "(scaling, log1p, the reconstruction error, ...) must be inside the saved model.")

    out = RESULTS / f"lab4_model_{_slug(name)}"  # one per contender: Colab downloads only after the cell ends
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    shutil.copy2(src, out / src.name)
    versions = _versions()
    card = {
        "name": f"{team}-{_slug(name)}",
        "file": src.name,
        "format": fmt,
        "features": FEATURES,
        "threshold": float(f"{r['threshold']:.6g}"),
        "trained_on": ("Lab 3 harness, last cross-validation fold: "
                       f"{'50% subsample, 3 folds' if r['quick'] else 'all data, 5 folds'}; the model saw "
                       f"{'two thirds' if r['quick'] else '80%'} of it. Threshold: 0.5% of the legitimate "
                       "held-out transactions are flagged."),
        "lab3": {"pr_auc": round(float(r["pr_auc"]), 3), "recall_at_budget": round(float(r["recall"]), 3)},
        "versions": versions,
    }
    (out / "model_card.json").write_text(json.dumps(card, indent=2) + "\n")
    zip_path = RESULTS / f"{out.name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in out.iterdir():
            z.write(f, f.name)

    print(f"OK: {src.name} ({fmt}) gives the same scores as your notebook. Threshold {card['threshold']}.")
    print(json.dumps({k: card[k] for k in ("name", "file", "format", "threshold", "versions")}, indent=2))
    key = {"joblib": "sklearn", "xgboost-json": "xgboost"}.get(fmt)  # ONNX needs neither
    if key and versions.get(key) and versions[key] != LAB4_IMAGE[key]:
        print(f"Watch out: you trained with {key} {versions[key]}; Lab 4's container runs {LAB4_IMAGE[key]}. "
              "Check the container's log in Lab 4.")
    print(f"\nFor Lab 4: unzip {zip_path.name} into lab4-ship/model/ on your laptop "
          "(model_card.json and the model file side by side).")
    if IN_COLAB:
        try:
            from google.colab import files
            files.download(str(zip_path))
        except Exception as e:  # pop-up blocked, or not in a notebook
            print(f"Automatic download did not start ({type(e).__name__}). Download it yourself: "
                  f"Files pane (folder icon) → {zip_path.relative_to(HERE.parent)} → right-click → Download.")
    else:
        print(f"Zip: {zip_path}\nOr, from lab3-bakeoff/: cp results/{out.name}/* ../lab4-ship/model/")
    return out


# --- command line -------------------------------------------------------------------------------
def main(argv=None):
    p = argparse.ArgumentParser(description="Lab 3 bake-off: cross-validate contenders from contenders/.")
    p.add_argument("contenders", nargs="*", help="file names in contenders/, e.g. dummy xgboost_model")
    p.add_argument("--all", action="store_true", help="every file in contenders/")
    p.add_argument("--quick", action="store_true", help="3 folds on a stratified 50%% sample")
    a = p.parse_args(argv)
    sys.path.insert(0, str(HERE))
    names = sorted(f.stem for f in (HERE / "contenders").glob("*.py") if f.stem != "__init__") if a.all else a.contenders
    if not names:
        p.error("name at least one contender, or use --all")
    run(names, quick=a.quick)


if __name__ == "__main__":
    main()
