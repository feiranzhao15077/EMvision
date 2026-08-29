"""Independently replay WP3A metrics and frozen-protocol bookkeeping."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.constants import C0
from src.fdtd_convergence import discretization, angular_error_metrics
from src.mie_cylinder import mie_pec_cylinder_rcs, mie_plasma_cylinder_rcs


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def close(a, b, atol=1e-11, rtol=1e-11):
    return bool(np.isclose(a, b, atol=atol, rtol=rtol))


def verify(path):
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    failures, checks = [], 0

    def check(condition, name):
        nonlocal checks
        checks += 1
        if not condition:
            failures.append(name)

    protocol_path = ROOT / "docs/validation/simulation_only_stage3_wp3a_protocol.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    check(data["protocol"] == protocol, "embedded protocol differs from frozen file")
    npz_path = path.parent / data["curves_file"]
    check(sha256(npz_path) == data["curves_sha256"], "curve archive hash")
    for rel, digest in data["source_sha256"].items():
        check(sha256(ROOT / rel) == digest, f"source hash {rel}")
    expected = 2 if data["mode"] == "smoke" else 32
    check(len(data["rows"]) == expected, "row count")
    bank = np.load(npz_path, allow_pickle=False)
    keys = set()

    for row in data["rows"]:
        key = row["key"]
        check(key not in keys, f"unique key {key}")
        keys.add(key)
        mc = protocol["models"][row["model"]]
        g = protocol["grid"]
        disc = discretization(
            mc["radius_m"], mc["f_peak_hz"], row["cells_per_lambda"],
            row["time_factor"], row["contour_margin_lambda"],
            g["pml_cells"], g["tf_margin_lambda"], g["source_offset_lambda"])
        for field, value in disc.items():
            check(close(row["discretization"][field], value), f"{key} disc {field}")
        info = row["solver_info"]
        check(close(info["ds"], disc["ds_m"]), f"{key} solver ds")
        check(info["nx"] == disc["nx"] and info["ny"] == disc["ny"], f"{key} solver shape")
        check(info["nsteps"] == disc["nsteps"], f"{key} solver nsteps")
        expected_residual = info["contour_residual"] / info["peak_incident_field"]
        check(close(info["normalized_contour_residual"], expected_residual),
              f"{key} normalized residual")
        phi = bank[f"{key}__phi_deg"]
        check(phi.shape == (721,) and close(phi[360], 180.0), f"{key} angle grid")
        for stored in row["frequencies"]:
            f = stored["frequency_hz"]
            fdtd = bank[f"{key}__fdtd_{f:g}"]
            saved_ref = bank[f"{key}__reference_{f:g}"]
            k0a = 2.0 * np.pi * f / C0 * mc["radius_m"]
            if row["model"] == "pec":
                ref = mie_pec_cylinder_rcs(k0a, phi, radius=mc["radius_m"])
            else:
                ref = mie_plasma_cylinder_rcs(
                    k0a, 2.0 * np.pi * f,
                    2.0 * np.pi * mc["plasma_frequency_hz"],
                    2.0 * np.pi * mc["collision_frequency_hz"],
                    phi, radius=mc["radius_m"])
            check(np.allclose(saved_ref, ref, atol=1e-12, rtol=1e-12),
                  f"{key} reference {f:g}")
            replay = angular_error_metrics(fdtd, ref, phi)
            for name, value in replay.items():
                check(close(stored[name], value), f"{key} {f:g} {name}")
    return {"checks": checks, "failures": failures, "results_sha256": sha256(path)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path", nargs="?", default="data/simulation_only_stage3_wp3a/results.json")
    parser.add_argument("--record", default="docs/validation/simulation_only_stage3_wp3a_verification.json")
    args = parser.parse_args()
    result = verify(ROOT / args.path)
    record = ROOT / args.record
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"WP3A checks={result['checks']} failures={len(result['failures'])}")
    if result["failures"]:
        raise SystemExit("\n".join(result["failures"][:20]))


if __name__ == "__main__":
    main()
