import io, json, subprocess, threading
from collections import deque
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
from flask import Blueprint, request
from xgboost import Booster, DMatrix
import vision
from engine import estimate, RANGES

api = Blueprint("tools", __name__)
recent = deque(maxlen=250)
mutex = threading.Lock()


@lru_cache
def booster(name):
    b = Booster()
    b.load_model(name + ".ubj")
    b.set_param({"nthread": 1})
    return b


def explain(name, keys, x):
    vals = (
        booster(name)
        .predict(DMatrix(np.array([x]), nthread=1), pred_contribs=True)[0]
        .astype(float)
    )
    return dict(
        base=round(vals[-1], 3),
        effects=dict(zip(keys, vals[:-1].round(3))),
        prediction=round(sum(vals), 3),
    )


def budget(data):
    result = estimate(data)
    area = data["area"]
    items = [
        ("Cement", "bags", 0.42, "cement"),
        ("Steel", "kg", 4.2, "steel"),
        ("Labour", "sq ft", 1, "labor"),
        ("Finishes", "sq ft", 1, "finish"),
    ]
    result["boq"] = []
    for item, unit, f, k in items:
        qty = round(area * f, 3)
        result["boq"].append([item, unit, qty, data[k], round(qty * data[k], 2)])
    result["subtotal"] = round(sum(r[-1] for r in result["boq"]), 2)
    keys = list(RANGES)[1:]
    x = [data[k] for k in keys]
    result["shap"] = explain("budget", keys, x)
    with mutex:
        recent.append(x)
    return result


@api.get("/api/drift")
def drift():
    with mutex:
        rows = list(recent)
    if len(rows) < 50:
        return dict(count=len(rows), status="Collecting 50 estimates")
    ref = np.load("reference.npy")
    psi = {}
    for i, k in enumerate(list(RANGES)[1:]):
        edges = np.linspace(*RANGES[k], 6)

        def freq(x):
            counts = np.histogram(x, edges)[0] + 0.5
            return counts / counts.sum()

        p, q = freq(ref[:, i]), freq(np.array(rows)[:, i])
        psi[k] = round(float(((q - p) * np.log(q / p)).sum()), 3)
    return dict(
        count=len(rows),
        psi=psi,
        status="Review input shift"
        if max(psi.values()) >= 0.25
        else "Within threshold",
    )


@api.post("/api/strength")
def strength():
    data = request.get_json(silent=True)
    specs = dict(
        cement=(102, 540),
        slag=(0, 360),
        ash=(0, 201),
        water=(121, 247),
        plasticizer=(0, 33),
        coarse=(801, 1145),
        fine=(594, 993),
        days=(1, 365),
    )
    x = []
    for k, (lo, hi) in specs.items():
        v = data.get(k) if isinstance(data, dict) else None
        if (
            type(v) not in (int, float)
            or not lo <= v <= hi
            or (k == "days" and int(v) != v)
        ):
            raise ValueError(f"Check {k} ({lo}–{hi})")
        x.append(v)
    return dict(
        **explain("strength", specs, x),
        metrics=json.loads(Path("strength.json").read_text()),
    )


def run(args, data):
    return subprocess.run(
        args,
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=12,
        check=True,
    ).stdout


@api.post("/api/ocr")
def extract():
    file = request.files.get("file")
    if not file:
        raise ValueError("Select an image or PDF.")
    if not vision.lock.acquire(False):
        return dict(error="Scanner busy. Retry shortly."), 503
    try:
        data = file.read()
        if data.startswith(b"%PDF-"):
            data = run(
                ["pdftoppm", "-singlefile", "-scale-to", "1550", "-gray", "-"], data
            )
        else:
            data = cv2.imencode(
                ".png", cv2.cvtColor(vision.read(data), cv2.COLOR_RGB2GRAY)
            )[1].tobytes()
        value = (
            run(["tesseract", "stdin", "stdout", "-l", "eng"], data).decode().strip()
        )
        if not value:
            raise ValueError("No readable text. Try a clearer scan.")
        return dict(text=value[:20000], truncated=len(value) > 20000)
    except (OSError, subprocess.SubprocessError):
        raise ValueError("Unable to read document. Use an unlocked PDF or clear image.")
    finally:
        vision.lock.release()
