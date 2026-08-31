"""Verify frozen resource-allocation and third-generator result bundles."""
import json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def finite(value):
    return isinstance(value, (int, float)) and math.isfinite(value)

def verify_resource():
    p = ROOT / "data/resource_allocation/results.json"
    j = json.loads(p.read_text(encoding="utf-8"))
    assert j["status"] == "complete" and len(j["runs"]) == 6
    names = set(j["summary"])
    assert names == {"channel_priority", "generator_priority", "parameter_priority", "balanced_partial", "all_matched_reference"}
    for run in j["runs"]:
        assert set(run["strategies"]) == names
        for item in run["strategies"].values():
            assert item["n_train"] == 600
            assert finite(item["macro_f1"]) and finite(item["accuracy"])
            assert 0 <= item["macro_f1"] <= 1 and 0 <= item["accuracy"] <= 1
    for item in j["summary"].values():
        assert finite(item["macro_f1"]["mean"]) and finite(item["accuracy"]["mean"])
    return 1

def verify_third():
    p = ROOT / "data/third_generator/results.json"
    j = json.loads(p.read_text(encoding="utf-8"))
    assert j["status"] == "complete" and len(j["runs"]) == 6
    names = {"segmented_source_fixed", "segmented_channel_adapted", "segmented_full_match", "sparse_target_reference"}
    for run in j["runs"]:
        assert set(run["metrics"]) == names
        for item in run["metrics"].values():
            assert finite(item["macro_f1"]) and finite(item["accuracy"])
            assert 0 <= item["macro_f1"] <= 1 and 0 <= item["accuracy"] <= 1
    assert j["summary"]["sparse_target_reference"]["macro_f1"] > 0.99
    return 1

if __name__ == "__main__":
    print(f"NEW_EXPERIMENTS_VERIFY resource={verify_resource()} third_generator={verify_third()}")
