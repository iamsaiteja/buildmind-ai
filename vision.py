"""No uploads are persisted. All output boxes are suggestions for review."""

import base64, io, threading
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageOps

cv.setNumThreads(1)
WEIGHTS = Path("helmet.onnx")
lock = threading.Lock()
_session = None


def read(data):
    try:
        with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as photo:
            if photo.width * photo.height > 16000000 or min(photo.size) < 48:
                raise ValueError()
            photo.thumbnail((1200, 1200))
            return np.array(ImageOps.exif_transpose(photo).convert("RGB"))
    except Exception:
        raise ValueError(
            "Choose a JPG, PNG or WebP between 48 px per side and 16 megapixels."
        ) from None


def cracks(image):
    gray = cv.cvtColor(image, cv.COLOR_RGB2GRAY)
    gray = cv.GaussianBlur(gray, (3, 3), 0)
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (13, 13))
    dark = cv.morphologyEx(gray, cv.MORPH_BLACKHAT, kernel)
    mask = cv.threshold(
        dark, max(22, float(dark.mean() + 2 * dark.std())), 255, cv.THRESH_BINARY
    )[1]
    mask = cv.morphologyEx(mask, cv.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    contours, _ = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    hits = []
    for c in sorted(contours, key=lambda c: cv.arcLength(c, True), reverse=True)[:160]:
        x, y, w, h = cv.boundingRect(c)
        length = cv.arcLength(c, True)
        if (
            max(w, h) < max(16, min(gray.shape) * 0.05)
            or cv.contourArea(c) > length * 4
        ):
            continue
        cv.drawContours(image, [c], -1, (255, 94, 45), 2)
        hits.append(dict(label="Linear mark", box=[x, y, w, h]))
        if len(hits) >= 30:
            break
    return hits


def detector():
    global _session
    if _session is None:
        import onnxruntime as ort

        cfg = ort.SessionOptions()
        cfg.intra_op_num_threads = 2
        cfg.inter_op_num_threads = 1
        cfg.enable_cpu_mem_arena = False
        cfg.enable_mem_pattern = False
        cfg.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        _session = ort.InferenceSession(
            str(WEIGHTS), cfg, providers=["CPUExecutionProvider"]
        )
    return _session


def helmets(image):
    model = detector()
    h, w = image.shape[:2]
    inp = model.get_inputs()[0]
    size = inp.shape[-1] if isinstance(inp.shape[-1], int) else 640
    scale = size / max(h, w)
    nw, nh = round(w * scale), round(h * scale)
    x, y = (size - nw) // 2, (size - nh) // 2
    padded = np.full((size, size, 3), 114, np.uint8)
    padded[y : y + nh, x : x + nw] = cv.resize(image, (nw, nh))
    tensor = padded.transpose(2, 0, 1)[None].astype(np.float32) / 255
    out = model.run(None, {inp.name: tensor})[0][0]
    if out.shape[0] == 18:
        out = out.T
    if out.shape[1] != 18:
        raise RuntimeError("Unexpected class count")
    boxes = []
    scores = []
    ids = []
    for row in out[np.max(out[:, 4:], axis=1) >= 0.40]:
        cat = int(row[4:].argmax())
        if cat not in (3, 8):
            continue
        cx, cy, bw, bh = map(float, row[:4])
        left = max(0, round((cx - bw / 2 - x) / scale))
        top = max(0, round((cy - bh / 2 - y) / scale))
        right = min(w, round((cx + bw / 2 - x) / scale))
        bottom = min(h, round((cy + bh / 2 - y) / scale))
        if right <= left or bottom <= top:
            continue
        boxes.append([left, top, right - left, bottom - top])
        ids.append(cat)
        scores.append(float(row[cat + 4]))
    hits = []
    for i in np.asarray(cv.dnn.NMSBoxes(boxes, scores, 0.39, 0.45)).flatten()[:40]:
        a, b, c, d = boxes[i]
        name = "Hardhat" if ids[i] == 3 else "Possible missing hardhat"
        color = (32, 204, 181) if ids[i] == 3 else (255, 96, 44)
        cv.rectangle(image, (a, b), (a + c, b + d), color, 3)
        cv.putText(
            image,
            str(len(hits) + 1),
            (a, max(18, b - 3)),
            cv.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )
        hits.append(dict(label=name, box=boxes[i], score=round(scores[i] * 100)))
    return hits


def analyze(raw, task):
    if not lock.acquire(blocking=False):
        raise BlockingIOError()
    try:
        image = read(raw)
        hits = {"cracks": cracks, "helmets": helmets, "segment": segment}[task](image)
        img = cv.imencode(".jpg", cv.cvtColor(image, cv.COLOR_RGB2BGR))[1]
        return dict(
            hits=hits,
            preview="data:image/jpeg;base64," + base64.b64encode(img).decode(),
            notice="Review the original image. Missed detections and false positives are possible. No structural or PPE clearance.",
        )
    finally:
        lock.release()


def segment(image):
    import json, onnxruntime as ort

    cfg = ort.SessionOptions()
    cfg.intra_op_num_threads = 1
    bundle = json.loads(Path("mask.json").read_text())
    model = ort.InferenceSession(
        base64.b64decode(bundle["model"]), cfg, providers=["CPUExecutionProvider"]
    )
    x = cv.resize(
        cv.cvtColor(image, cv.COLOR_RGB2GRAY), (128, 128), interpolation=cv.INTER_AREA
    )
    logits = model.run(
        None, {model.get_inputs()[0].name: x.astype(np.float32)[None, None] / 255}
    )[0][0, 0]
    t = bundle["threshold"]
    mask = (
        cv.resize(
            (logits > np.log(t / (1 - t))).astype("uint8"),
            image.shape[1::-1],
            interpolation=cv.INTER_NEAREST,
        )
        > 0
    )
    image[mask] = image[mask] * 0.35 + np.array([255, 84, 20]) * 0.65
    return [
        dict(
            label="Candidate pixels",
            coverage=round(100 * float(mask.mean()), 3),
            test_dice=round(bundle["dice"], 3),
        )
    ]
