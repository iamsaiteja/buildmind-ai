"""Evaluate production inference against Ultralytics Construction-PPE validation images."""

import sys, zipfile
from collections import Counter
import vision


def iou(a, b):
    x, y, w, h = a
    u, v, m, n = b
    overlap = max(0, min(x + w, u + m) - max(x, u)) * max(
        0, min(y + h, v + n) - max(y, v)
    )
    return overlap / (w * h + m * n - overlap)


def evaluate(path):
    labels = {0: "Hardhat", 6: "Possible missing hardhat"}
    truth, found, matches = Counter(), Counter(), Counter()
    with zipfile.ZipFile(path) as z:
        names = sorted(
            n for n in z.namelist() if "/images/val/" in n and n.endswith(".jpg")
        )
        assert len(names) == 200
        for name in names:
            image = vision.read(z.read(name))
            h, w = image.shape[:2]
            boxes = {label: [] for label in labels.values()}
            for row in z.read(
                name.replace("/images/", "/labels/")[:-4] + ".txt"
            ).splitlines():
                cat, x, y, a, b = map(float, row.split())
                if cat in labels:
                    truth[labels[cat]] += 1
                    boxes[labels[cat]].append(
                        ((x - a / 2) * w, (y - b / 2) * h, a * w, b * h)
                    )
            for hit in sorted(vision.helmets(image), key=lambda v: -v["score"]):
                label = hit["label"]
                found[label] += 1
                remaining = boxes[label]
                if remaining:
                    best = max(remaining, key=lambda box: iou(hit["box"], box))
                    if iou(hit["box"], best) >= 0.5:
                        matches[label] += 1
                        remaining.remove(best)
    for label in labels.values():
        print(
            label,
            truth[label],
            found[label],
            matches[label],
            "precision",
            matches[label] / max(found[label], 1),
            "recall",
            matches[label] / max(truth[label], 1),
        )


if __name__ == "__main__":
    evaluate(sys.argv[1])
