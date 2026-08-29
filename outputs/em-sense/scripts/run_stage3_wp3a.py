"""Run the frozen simulation-only WP3A FDTD analytical-anchor matrix."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.fdtd_convergence import discretization, angular_error_metrics
from src.mie_cylinder import mie_pec_cylinder_rcs, mie_plasma_cylinder_rcs


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def reference(model, frequency, phi_deg, radius, model_config):
    k0a = 2.0 * np.pi * frequency / C0 * radius
    if model == "pec":
        return mie_pec_cylinder_rcs(k0a, phi_deg, radius=radius)
    return mie_plasma_cylinder_rcs(
        k0a, 2.0 * np.pi * frequency,
        2.0 * np.pi * model_config["plasma_frequency_hz"],
        2.0 * np.pi * model_config["collision_frequency_hz"],
        phi_deg, radius=radius,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/simulation_only_stage3_wp3a")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    output = ROOT / args.output
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output: {output}")
    output.mkdir(parents=True, exist_ok=True)

    protocol_path = ROOT / "docs/validation/simulation_only_stage3_wp3a_protocol.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    grid = protocol["grid"]
    cpls = [20] if args.smoke else grid["cells_per_lambda"]
    time_factors = [3.0] if args.smoke else grid["time_factors"]
    contours = [0.5] if args.smoke else grid["contour_margin_lambda"]
    rows, banks = [], {}
    expected = len(protocol["models"]) * len(cpls) * len(time_factors) * len(contours)
    run_index = 0
    started = time.time()

    for model, mc in protocol["models"].items():
        for cpl in cpls:
            for time_factor in time_factors:
                for contour_lambda in contours:
                    run_index += 1
                    disc = discretization(
                        mc["radius_m"], mc["f_peak_hz"], cpl, time_factor,
                        contour_lambda, grid["pml_cells"],
                        grid["tf_margin_lambda"], grid["source_offset_lambda"],
                    )
                    kwargs = dict(
                        radius=mc["radius_m"], f_peak=mc["f_peak_hz"],
                        freqs=tuple(mc["frequencies_hz"]),
                        cells_per_lambda=cpl, pml=grid["pml_cells"],
                        tf_margin=disc["tf_margin_cells"],
                        contour_margin=disc["contour_margin_cells"],
                        nsteps=disc["nsteps"],
                        source_offset=disc["source_offset_cells"],
                        pec=(model == "pec"),
                    )
                    if model == "drude":
                        kwargs.update(
                            plasma_omega_p=2.0 * np.pi * mc["plasma_frequency_hz"],
                            plasma_nu=2.0 * np.pi * mc["collision_frequency_hz"],
                        )
                    tick = time.time()
                    result = simulate_cylinder_rcs(**kwargs)
                    key = f"{model}_c{cpl}_t{time_factor:g}_m{contour_lambda:g}"
                    bank = {"phi_deg": result["phi_deg"]}
                    frequency_rows = []
                    for frequency in mc["frequencies_hz"]:
                        ref = reference(model, frequency, result["phi_deg"], mc["radius_m"], mc)
                        fdtd = result["sigma_fdtd"][frequency]
                        bank[f"fdtd_{frequency:g}"] = fdtd
                        bank[f"reference_{frequency:g}"] = ref
                        metrics = angular_error_metrics(fdtd, ref, result["phi_deg"])
                        metrics["frequency_hz"] = frequency
                        frequency_rows.append(metrics)
                    banks[key] = bank
                    row = {
                        "key": key, "model": model, "cells_per_lambda": cpl,
                        "time_factor": time_factor,
                        "contour_margin_lambda": contour_lambda,
                        "discretization": disc,
                        "solver_info": {
                            k: result["info"][k] for k in
                            ("ds", "dt", "nx", "ny", "r_cells", "nsteps",
                             "contour_residual", "peak_incident_field",
                             "normalized_contour_residual")
                        },
                        "frequencies": frequency_rows,
                        "elapsed_seconds": time.time() - tick,
                    }
                    rows.append(row)
                    progress = {"completed": run_index, "expected": expected,
                                "last_key": key, "elapsed_seconds": time.time() - started}
                    (output / "progress.json").write_text(
                        json.dumps(progress, indent=2) + "\n", encoding="utf-8")
                    print(f"[{run_index}/{expected}] {key} {row['elapsed_seconds']:.1f}s",
                          flush=True)

    npz_path = output / "curves.npz"
    flat = {}
    for key, bank in banks.items():
        for name, value in bank.items():
            flat[f"{key}__{name}"] = np.asarray(value)
    np.savez_compressed(npz_path, **flat)
    source_paths = [
        protocol_path, ROOT / "src/fdtd2d.py", ROOT / "src/fdtd_convergence.py",
        ROOT / "src/mie_cylinder.py", Path(__file__).resolve(),
    ]
    document = {
        "mode": "smoke" if args.smoke else "frozen_full",
        "protocol": protocol, "rows": rows,
        "curves_file": npz_path.name, "curves_sha256": sha256(npz_path),
        "source_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): sha256(p)
                          for p in source_paths},
        "elapsed_seconds": time.time() - started,
    }
    (output / "results.json").write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(output / "results.json")


if __name__ == "__main__":
    main()
