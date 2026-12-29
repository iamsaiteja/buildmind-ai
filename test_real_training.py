import json
import os
import numpy as np
import pytest
from real_training import FEATURES, ROOT, load_approved, run

WORKBOOK = os.environ.get("BUILDMIND_TEST_WORKBOOK")
SOURCE = json.loads((ROOT / "training_sources.json").read_text())["concrete"]

def test_bad_digest_rejected(tmp_path):
    invalid = tmp_path / "bad.xlsx"
    invalid.write_bytes(b"not approved data")
    with pytest.raises(ValueError, match="checksum mismatch"):
        load_approved(invalid, SOURCE)

@pytest.mark.skipif(not WORKBOOK, reason="approved workbook is provided by data workflow")
def test_real_candidate(tmp_path):
    rows, original = load_approved(WORKBOOK, SOURCE)
    assert original == SOURCE["expected_rows"]
    assert len(rows) <= original
    assert rows.shape[1] == len(FEATURES) + 1 and np.isfinite(rows).all()
    report = run(WORKBOOK, tmp_path)
    assert report["training_records"] + report["held_out_records"] == len(rows)
    assert report["training_mix_groups"] + report["held_out_mix_groups"] == report["distinct_mix_groups"]
    assert report["candidate_mae_mpa"] >= 0
    assert not report["promoted_to_live"]
    assert not report["independent_site_validation"]
    assert (tmp_path / "rac_candidate.ubj").is_file()
    shipped = json.loads((ROOT / "static/training-report.json").read_text())
    assert shipped["source"] == report["source"]
    assert shipped["source_records"] == report["source_records"]
    assert shipped["unique_records"] == report["unique_records"]
    assert abs(shipped["candidate_mae_mpa"] - report["candidate_mae_mpa"]) < .05
