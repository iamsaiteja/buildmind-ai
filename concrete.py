"""Reproducible grouped evaluation on Yeh's UCI concrete dataset, CC BY 4.0."""

import hashlib, io, json, sys, urllib.request, zipfile
from pathlib import Path
import numpy as np
import xlrd
from sklearn.model_selection import GroupShuffleSplit
from xgboost import XGBRegressor

url = "https://archive.ics.uci.edu/static/public/165/concrete+compressive+strength.zip"
raw = (
    Path(sys.argv[1]).read_bytes()
    if len(sys.argv) > 1
    else urllib.request.urlopen(url, timeout=60).read()
)
assert (
    hashlib.sha256(raw).hexdigest()
    == "dad85d14de8aee4e07479daa774e6b569a313715b71a3b92c95a07cf91c2c9a7"
)
book = xlrd.open_workbook(
    file_contents=zipfile.ZipFile(io.BytesIO(raw)).read("Concrete_Data.xls")
)
s = book.sheet_by_index(0)
rows = np.array([s.row_values(i) for i in range(1, s.nrows)], dtype=float)
assert rows.shape == (1030, 9) and np.isfinite(rows).all()
x, y = rows[:, :8], rows[:, 8]
groups = np.unique(x[:, :7], axis=0, return_inverse=True)[1]
a, b = next(
    GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(x, y, groups)
)
m = XGBRegressor(
    n_estimators=180, max_depth=4, learning_rate=0.07, n_jobs=2, random_state=42
)
m.fit(x[a], y[a])
pred = m.predict(x[b])
mae = float(abs(pred - y[b]).mean())
stats = dict(
    train=len(a),
    test=len(b),
    mae=round(mae, 3),
    baseline=round(float(abs(np.median(y[a]) - y[b]).mean()), 3),
)
print(stats)
assert mae < min(8, stats["baseline"])
m.save_model("strength.ubj")
Path("strength.json").write_text(json.dumps(stats))
