"""Build all tabular and document assets from reproducible, fictional data."""

from pathlib import Path
import json, os

os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
os.environ.setdefault("MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR", "false")
import mlflow
import numpy as np
from fairlearn.metrics import MetricFrame
from sklearn.metrics import mean_absolute_percentage_error, accuracy_score
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from xgboost import XGBRegressor

rng = np.random.default_rng(42)
n = 6000
floors = rng.integers(1, 6, n)
cement = rng.uniform(280, 580, n)
steel = rng.uniform(45, 95, n)
labor = rng.uniform(250, 700, n)
finish = rng.uniform(180, 1200, n)
x = np.column_stack([floors, cement, steel, labor, finish])
# Fictional quantities per square foot. Not a local price survey.
y = (
    0.42 * cement + 4.2 * steel + labor + finish + 490 + 38 * (floors - 1)
) * rng.normal(1, 0.035, n)
model = XGBRegressor(
    n_estimators=110,
    max_depth=4,
    n_jobs=2,
    learning_rate=0.12,
    random_state=42,
    monotone_constraints="(1,1,1,1,1)",
    base_score=2000,
)
model.fit(x[:5000], y[:5000])
model.save_model("budget.ubj")
np.save("reference.npy", x[:5000])
pred = model.predict(x[5000:])
frame = MetricFrame(
    metrics=mean_absolute_percentage_error,
    y_true=y[5000:],
    y_pred=pred,
    sensitive_features=floors[5000:],
)
scores = {str(k): round(float(v) * 100, 2) for k, v in frame.by_group.items()}
classes = {
    "Invoice": [
        "tax invoice gstin amount payable",
        "invoice number tax due bill",
        "payment due taxable value gst",
        "invoice balance due date amount",
        "bill to gstin invoice tax",
        "invoice total payable receipt",
    ],
    "Quotation": [
        "quotation estimate offer validity",
        "quoted rate valid for days",
        "price offer estimate exclusions",
        "quotation valid until rates",
        "quotation supply estimated price",
        "estimate labour quote validity",
    ],
    "Purchase order": [
        "purchase order PO number deliver by",
        "order number delivery address",
        "purchase order supplier quantity",
        "PO delivery schedule dispatch",
        "purchase order materials ordered",
        "order placed delivery quantity",
    ],
    "Agreement": [
        "agreement between parties terms",
        "contract signed by contractor",
        "agreement parties obligations",
        "whereas parties agree terms",
        "contract duration signature clause",
        "agreement signed scope termination",
    ],
}
rows = [
    (t + " " + m, k)
    for k, phrases in classes.items()
    for t in phrases
    for m in ["cement", "steel", "painting", "tiles"]
]
vector = CountVectorizer(binary=True)
features = vector.fit_transform([v for v, _ in rows])
clf = MultinomialNB().fit(features, [k for _, k in rows])
examples = [
    "gst tax invoice payable",
    "bill due amount",
    "estimated price offer",
    "quotation rates valid",
    "PO purchase delivery",
    "ordered materials dispatch",
    "contract parties signed",
    "agreement termination clause",
]
acc = accuracy_score(
    [k for k in classes for _ in range(2)], clf.predict(vector.transform(examples))
)
metrics = {
    "cost_mape_pct": round(float(frame.overall) * 100, 2),
    "floor_group_gap_pp": round(max(scores.values()) - min(scores.values()), 2),
    "document_accuracy": float(acc),
}
mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "./mlruns"))
mlflow.set_experiment("buildmind-synthetic")
with mlflow.start_run() as run:
    mlflow.log_params(
        {
            "cost_training_rows": 5000,
            "holdout": 1000,
            "seed": 42,
            "text_training_rows": len(rows),
            "text_holdout": 8,
        }
    )
    mlflow.log_metrics(metrics)
    bundle = {
        "metrics": metrics,
        "groups": scores,
        "run": run.info.run_id,
        "trees": [
            json.loads(t) for t in model.get_booster().get_dump(dump_format="json")
        ],
        "classes": clf.classes_.tolist(),
        "words": vector.get_feature_names_out().tolist(),
        "logp": clf.feature_log_prob_.tolist(),
    }
    Path("models.json").write_text(json.dumps(bundle, separators=(",", ":")))
    from engine import unit_cost

    assert max(abs(unit_cost(a) - b) for a, b in zip(x[5000:], pred)) < 0.05
    print(metrics, scores)
