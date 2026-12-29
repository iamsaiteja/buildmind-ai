import json, math, re
from pathlib import Path
from functools import lru_cache


@lru_cache(maxsize=1)
def assets():
    return json.loads(Path(__file__).with_name("models.json").read_text())


def unit_cost(x):
    value = 2000.0
    for node in assets()["trees"]:
        while "leaf" not in node:
            child = (
                node["yes"]
                if x[int(node["split"][1:])] < node["split_condition"]
                else node["no"]
            )
            node = next(c for c in node["children"] if c["nodeid"] == child)
        value += node["leaf"]
    return value


RANGES = {
    "area": (300, 50000),
    "floors": (1, 5),
    "cement": (280, 580),
    "steel": (45, 95),
    "labor": (250, 700),
    "finish": (180, 1200),
}


def estimate(data):
    vals = []
    for k, (lo, hi) in RANGES.items():
        v = data.get(k)
        if (
            type(v) not in (float, int)
            or not lo <= v <= hi
            or (k == "floors" and int(v) != v)
        ):
            raise ValueError(f"Check {k} ({lo}–{hi}).")
        vals.append(v)
    area, f, c, s, l, t = vals
    rate = unit_cost(vals[1:])
    components = {
        "Cement": 0.42 * c,
        "Steel": 4.2 * s,
        "Labour": l,
        "Finishes": t,
        "Other works": 490 + 38 * (f - 1),
    }
    return {
        "total": round(rate * area),
        "per_sqft": round(rate, 2),
        "shares": {
            k: round(v / sum(components.values()) * 100, 1)
            for k, v in components.items()
        },
        "basis": "Synthetic planning estimate. Excludes land, permits, taxes and financing.",
    }


def classify(text):
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 20000:
        raise ValueError("Enter 1–20,000 characters.")
    data = assets()
    words = set(re.findall(r"\b\w\w+\b", text.lower()))
    matched = [
        (i, w)
        for i, w in enumerate(data["words"])
        if w in words and w not in ("cement", "painting", "tiles", "steel")
    ]
    if not matched:
        return {"label": "Needs review", "score": 0, "terms": []}
    scores = [sum(row[i] for i, _ in matched) for row in data["logp"]]
    p = 1 / sum(math.exp(v - max(scores)) for v in scores)
    label = data["classes"][scores.index(max(scores))] if p >= 0.6 else "Needs review"
    return dict(
        label=label, score=round(100 * p, 1), terms=[w for _, w in matched[:12]]
    )
