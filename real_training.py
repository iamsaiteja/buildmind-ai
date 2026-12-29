"""Train and evaluate a separate recycled-aggregate research candidate.

Do not mix the IIT cube tests with the current eight-input UCI predictor.
The additional recycled aggregate and admixture features affect strength.
The candidate is never promoted automatically.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import openpyxl
from sklearn.model_selection import GroupShuffleSplit
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parent
HEADER = (
    "Serial_No", "cement", "flyash", "GGBS", "MK", "TCM", "water", "water_TCM",
    "SP", "VMA", "NCA_20_DOWN", "NCA_10_DOWN", "RCA_20_DOWN", "RCA_10_DOWN",
    "SAND", "AGE", "CS",
)
# TCM and water_TCM are redundant derived values. Exclude them from predictors;
# never confuse the identifier or measured output with an input.
FEATURES = [h for h in HEADER[1:-1] if h not in {"TCM", "water_TCM"}]


def load_approved(path, source):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("Unapproved source bytes: checksum mismatch")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = wb["data"]
        values = sheet.iter_rows(values_only=True)
        if tuple(next(values)) != HEADER:
            raise ValueError("Unexpected column schema")
        rows = list(values)
    finally:
        wb.close()
    if len(rows) != source["expected_rows"]:
        raise ValueError("Unexpected row count")
    # No imputation, guessed units, or fake labels.
    a = np.asarray([[row[HEADER.index(k)] for k in FEATURES + ["CS"]] for row in rows], dtype=float)
    if not np.isfinite(a).all() or (a < 0).any() or (a[:, -2:] <= 0).any():
        raise ValueError("Invalid or missing measurements")
    original_count = len(a)
    a = np.unique(a, axis=0)
    return a, original_count


def train(a):
    x, y = a[:, :-1], a[:, -1]
    # Keep all curing ages and replicate tests for one recipe together.
    groups = np.unique(x[:, :-1], axis=0, return_inverse=True)[1]
    if len(np.unique(groups)) < 10:
        raise ValueError("Not enough distinct mixes for grouped validation")
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42).split(x, y, groups))
    if set(groups[tr]) & set(groups[te]):
        raise AssertionError("Mixture group leakage")
    model = XGBRegressor(n_estimators=180, max_depth=3, learning_rate=.05, n_jobs=2, random_state=42)
    model.fit(x[tr], y[tr])
    err = float(np.abs(model.predict(x[te]) - y[te]).mean())
    baseline = float(np.abs(np.median(y[tr]) - y[te]).mean())
    return model, {
        "unique_records": len(a), "distinct_mix_groups": len(np.unique(groups)),
        "training_records": len(tr), "held_out_records": len(te),
        "training_mix_groups": len(np.unique(groups[tr])), "held_out_mix_groups": len(np.unique(groups[te])),
        "candidate_mae_mpa": round(err, 3), "median_baseline_mae_mpa": round(baseline, 3),
        "beats_median_baseline": bool(err < baseline),
        "independent_site_validation": False, "promoted_to_live": False,
    }


def run(path, output, manifest=ROOT / "training_sources.json"):
    source = json.loads(Path(manifest).read_text())["concrete"]
    a, original_count = load_approved(path, source)
    model, metrics = train(a)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "status": "research_candidate", "model": "XGBoost recycled-aggregate concrete",
        "source": source, "input_features": FEATURES, "source_records": original_count,
        **metrics,
        "limitations": "Grouped holdout from one laboratory, not independent site validation. Separate schema from live UCI model. Not for structural decisions.",
    }
    model.save_model(str(output / "rac_candidate.ubj"))
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("workbook")
    parser.add_argument("--output", default=".field-candidate")
    parser.add_argument("--manifest", default=str(ROOT / "training_sources.json"))
    args = parser.parse_args()
    print(json.dumps(run(args.workbook, args.output, args.manifest), indent=2))
