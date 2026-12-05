"""The swap test: does this service meet CONTRACT.md?

    docker compose run --rm check          (inside Docker, against the api service)
    python check.py --url http://localhost:8000   (from your laptop, standard library only)

Prints every check and ends with PASS or FAIL (exit code 0 or 1).
It does not judge how good the model is.
"""
import argparse
import json
import math
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
FEATURES = [f"V{i}" for i in range(1, 29)] + ["Amount"]
results = []


def report(ok, name, detail=""):
    results.append(ok)
    mark = "ok  " if ok else "FAIL"
    print(f"  {mark}  {name}" + (f"\n          {detail}" if detail and not ok else ""))
    return ok


def call(url, method="GET", body=None, timeout=30):
    """Return (status, parsed JSON or raw text). Never raises for HTTP errors."""
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, raw = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read().decode(errors="replace")
    try:
        return status, json.loads(raw)
    except ValueError:
        return status, raw


def is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def short(x, n=200):
    s = x if isinstance(x, str) else json.dumps(x)
    return s if len(s) <= n else s[:n] + " …"


def wait_for_health(base, seconds):
    deadline = time.time() + seconds
    last = None
    while time.time() < deadline:
        try:
            return call(f"{base}/health", timeout=3)
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e:
            last = e
            time.sleep(1)
    return None, last


def check_health(base, wait):
    print(f"\nGET {base}/health (waiting up to {wait} s)")
    status, body = wait_for_health(base, wait)
    if status is None:
        report(False, "service answers", f"no answer: {body}. Is it running? Try: docker compose up")
        return None
    if not report(status == 200, "status 200", "" if status == 200 else f"got {status}: {short(body)}"):
        return None
    if not report(isinstance(body, dict), "JSON object", short(body)):
        return None
    report(body.get("status") == "ok", 'status is "ok"', f"got {body.get('status')!r}")
    report(isinstance(body.get("model"), str) and body.get("model") != "", "model is a name", f"got {body.get('model')!r}")
    v = body.get("versions")
    if report(isinstance(v, dict), "versions is an object", f"got {short(v)}"):
        missing = [k for k in ("python", "sklearn", "xgboost") if not isinstance(v.get(k), str)]
        report(not missing, "versions has python, sklearn, xgboost as strings", f"missing or not a string: {missing}" if missing else "")
    return body


def check_predict(base, rows, card):
    print(f"\nPOST {base}/predict with {len(rows)} transactions from samples/transactions.json")
    status, body = call(f"{base}/predict", "POST", {"transactions": rows})
    if status in (404, 405):
        report(False, "endpoint exists", f"got {status}: /predict is not implemented yet. Read CONTRACT.md.")
        return None
    if not report(status == 200, "status 200", "" if status == 200 else f"got {status}: {short(body)}"):
        return None
    if not report(isinstance(body, dict), "JSON object", short(body)):
        return None
    report(isinstance(body.get("model"), str) and body.get("model") != "", "model is a name", f"got {body.get('model')!r}")
    thr = body.get("threshold")
    report(is_number(thr), "threshold is a number", f"got {thr!r}")
    preds = body.get("predictions")
    if not report(isinstance(preds, list), "predictions is a list", f"got {short(preds)}"):
        return None
    if not report(len(preds) == len(rows), "one prediction per transaction", f"sent {len(rows)}, got {len(preds)}"):
        return None
    bad = [i for i, p in enumerate(preds) if not (isinstance(p, dict) and is_number(p.get("fraud_score")) and isinstance(p.get("is_fraud"), bool))]
    if not report(not bad, "each prediction has fraud_score (number) and is_fraud (true/false)",
                  f"rows {bad}: e.g. {short(preds[bad[0]])}" if bad else ""):
        return None
    if is_number(thr):
        wrong = [i for i, p in enumerate(preds) if p["is_fraud"] != (p["fraud_score"] >= thr)]
        report(not wrong, "is_fraud is true exactly when fraud_score >= threshold", f"rows {wrong}" if wrong else "")
    if card:
        if "name" in card:
            report(body.get("model") == card["name"], "model matches model/model_card.json",
                   f"API says {body.get('model')!r}, card says {card['name']!r}")
        if is_number(card.get("threshold")) and is_number(thr):
            report(math.isclose(thr, card["threshold"], rel_tol=1e-6, abs_tol=1e-9), "threshold matches model/model_card.json",
                   f"API says {thr}, card says {card['threshold']}")
    print(f"          scores: {', '.join(format(p['fraud_score'], '.4g') for p in preds)}")
    print(f"          flagged as fraud: {sum(p['is_fraud'] for p in preds)} of {len(preds)}")
    return [p["fraud_score"] for p in preds]


def check_order_and_single(base, rows, scores):
    print("\nSame transactions, other order and one at a time")
    status, body = call(f"{base}/predict", "POST", {"transactions": rows[::-1]})
    try:
        rev = [p["fraud_score"] for p in body["predictions"]][::-1]
        same = all(math.isclose(a, b, rel_tol=1e-5, abs_tol=1e-6) for a, b in zip(rev, scores))
        report(status == 200 and same, "predictions follow the input order")
    except (TypeError, KeyError):
        report(False, "predictions follow the input order", f"got {status}: {short(body)}")
    status, body = call(f"{base}/predict", "POST", {"transactions": rows[:1]})
    try:
        one = body["predictions"][0]["fraud_score"]
        report(status == 200 and math.isclose(one, scores[0], rel_tol=1e-5, abs_tol=1e-6), "a single transaction works")
    except (TypeError, KeyError, IndexError):
        report(False, "a single transaction works", f"got {status}: {short(body)}")


def check_invalid(base, rows):
    print("\nInvalid requests must give 422, never 500")
    no_amount = {k: v for k, v in rows[0].items() if k != "Amount"}
    text_v1 = dict(rows[0], V1="abc")
    cases = [
        ("a missing feature (no Amount)", {"transactions": [no_amount]}),
        ('a feature that is not a number ("V1": "abc")', {"transactions": [text_v1]}),
        ("an empty list of transactions", {"transactions": []}),
        ("1,001 transactions", {"transactions": [rows[0]] * 1001}),
    ]
    for name, payload in cases:
        status, body = call(f"{base}/predict", "POST", payload)
        detail = "" if status == 422 else f"got {status}: {short(body)}"
        report(status == 422, f"422 for {name}", detail)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://localhost:8000", help="base URL of the API (default: %(default)s)")
    ap.add_argument("--wait", type=int, default=30, help="seconds to wait for /health (default: %(default)s)")
    args = ap.parse_args()
    base = args.url.rstrip("/")

    rows = json.loads((HERE / "samples" / "transactions.json").read_text())["transactions"]
    assert all(list(r) == FEATURES for r in rows), "samples/transactions.json does not match the contract features"
    card_path = HERE / "model" / "model_card.json"
    card = json.loads(card_path.read_text()) if card_path.exists() else None
    print(f"Checking {base} against CONTRACT.md")
    print(f"model card: {'model/model_card.json, name ' + repr(card.get('name')) if card else 'none found (card checks skipped)'}")

    if check_health(base, args.wait) is not None:
        scores = check_predict(base, rows, card)
        if scores is not None:
            check_order_and_single(base, rows, scores)
            check_invalid(base, rows)

    passed = all(results) and len(results) > 0
    print(f"\n{sum(results)} of {len(results)} checks passed")
    print("PASS" if passed else "FAIL")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
