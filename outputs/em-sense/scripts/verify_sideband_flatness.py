"""Recompute transfer diagnostics and verify saved arrays and vacuum phase."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from check_sideband_flatness import calculate
from src.constants import C0


def main():
    directory = ROOT / "docs/validation/sideband_flatness"
    data = json.loads((directory/"results.json").read_text())
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    checks = 0
    for name, digest in data["source_sha256"].items():
        assert sha(ROOT/name) == digest, name
        checks += 1
    assert sha(directory/"responses.npz") == data["responses_sha256"]
    checks += 1
    config, bands, rows, arrays = calculate()
    assert bands == data["bands"] and rows == data["rows"]
    checks += 2
    with np.load(directory/"responses.npz", allow_pickle=False) as saved:
        assert set(saved.files) == set(arrays)
        for name, values in arrays.items():
            assert np.array_equal(saved[name], values), name
            checks += 1
        for band in bands:
            prefix = band+"__fp_0.0"
            offset = saved[prefix+"__offset_hz"]
            expected = np.exp(2j*np.pi*offset*config["thickness_m"]/C0)
            assert np.allclose(saved[prefix+"__relative_response"], expected, rtol=0, atol=5e-14)
            checks += 1
        for row in rows:
            prefix = row["band"]+"__fp_"+str(row["fp_ghz"])
            ratio = saved[prefix+"__relative_response"]
            stored = row["grid_checks"][-1]
            assert np.isclose(np.ptp(20*np.log10(np.abs(ratio))), stored["amplitude_span_db"], rtol=0, atol=1e-14)
            assert np.isclose(np.max(np.abs(ratio-1)), stored["max_complex_relative_difference"], rtol=0, atol=1e-14)
            checks += 2
    result = dict(status="passed", checks=checks, results_sha256=sha(directory/"results.json"),
                  verifier_sha256=sha(Path(__file__)),
                  scope="Analytic rerun, stored-array metrics, vacuum phase and uniform TMM consistency; not physical validation.")
    (directory/"verification.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
