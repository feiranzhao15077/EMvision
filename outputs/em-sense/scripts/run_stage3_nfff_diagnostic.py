"""Post-hoc NFFF diagnosis: empty-domain current subtraction."""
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
from src.constants import C0, ETA0
from src.fdtd2d import simulate_cylinder_rcs
from src.fdtd_convergence import discretization, angular_error_metrics
from src.mie_cylinder import mie_pec_cylinder_rcs, mie_plasma_cylinder_rcs


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def synthesize(result, J, Mx, My):
    phi = np.deg2rad(result["phi_deg"])
    curves = {}
    for fi, f in enumerate(result["freqs"]):
        k = 2.0 * np.pi * f / C0
        phase = np.exp(-1j * k * (
            result["xc"][:, None] * np.cos(phi)[None, :]
            + result["yc"][:, None] * np.sin(phi)[None, :]))
        integral = np.sum(
            (J[:, fi, None] + (
                Mx[:, fi, None] * np.sin(phi)[None, :]
                - My[:, fi, None] * np.cos(phi)[None, :]) / ETA0)
            * phase * result["info"]["ds"], axis=0)
        curves[f] = ((k / 4.0) * ETA0 ** 2 * np.abs(integral) ** 2
                     / np.abs(result["E_inc_ph"][fi]) ** 2)
    return curves


def mie(case_name, case, f, phi):
    k0a = 2.0 * np.pi * f / C0 * case["radius_m"]
    if case_name == "pec":
        return mie_pec_cylinder_rcs(k0a, phi, radius=case["radius_m"])
    return mie_plasma_cylinder_rcs(
        k0a, 2.0 * np.pi * f,
        2.0 * np.pi * case["plasma_frequency_hz"],
        2.0 * np.pi * case["collision_frequency_hz"],
        phi, radius=case["radius_m"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/simulation_only_stage3_nfff_diagnostic")
    args = parser.parse_args()
    output = ROOT / args.output
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"refusing to overwrite non-empty output: {output}")
    output.mkdir(parents=True, exist_ok=True)
    protocol_path = ROOT / "docs/validation/simulation_only_stage3_nfff_diagnostic_protocol.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    arrays, rows = {}, []
    started = time.time()
    for case_name, case in protocol["selected_cases"].items():
        for contour_lambda in protocol["shared"]["contour_margin_lambda"]:
            disc = discretization(
                case["radius_m"], case["f_peak_hz"], case["cells_per_lambda"],
                case["time_factor"], contour_lambda,
                protocol["shared"]["pml_cells"],
                protocol["shared"]["tf_margin_lambda"],
                protocol["shared"]["source_offset_lambda"])
            base = dict(
                radius=case["radius_m"], f_peak=case["f_peak_hz"],
                freqs=tuple(case["frequencies_hz"]),
                cells_per_lambda=case["cells_per_lambda"],
                pml=protocol["shared"]["pml_cells"],
                tf_margin=disc["tf_margin_cells"],
                contour_margin=disc["contour_margin_cells"],
                nsteps=disc["nsteps"],
                source_offset=disc["source_offset_cells"])
            target_kwargs = dict(base, pec=(case_name == "pec"))
            if case_name == "drude":
                target_kwargs.update(
                    plasma_omega_p=2.0 * np.pi * case["plasma_frequency_hz"],
                    plasma_nu=2.0 * np.pi * case["collision_frequency_hz"])
            tick = time.time()
            target = simulate_cylinder_rcs(**target_kwargs)
            empty = simulate_cylinder_rcs(**dict(base, pec=False))
            for name in ("phi_deg", "xc", "yc"):
                if not np.array_equal(target[name], empty[name]):
                    raise RuntimeError(f"target/empty {name} mismatch")
            incident_rel = np.max(np.abs(
                target["E_inc_ph"] - empty["E_inc_ph"])
                / np.maximum(np.abs(target["E_inc_ph"]), 1e-300))
            corrected = synthesize(
                target, target["J_ph"] - empty["J_ph"],
                target["Mx_ph"] - empty["Mx_ph"],
                target["My_ph"] - empty["My_ph"])
            empty_curves = synthesize(
                target, empty["J_ph"], empty["Mx_ph"], empty["My_ph"])
            key = f"{case_name}_m{contour_lambda:g}"
            arrays[f"{key}__phi_deg"] = target["phi_deg"]
            for name in ("J_ph", "Mx_ph", "My_ph", "E_inc_ph", "xc", "yc"):
                arrays[f"{key}__target_{name}"] = target[name]
                arrays[f"{key}__empty_{name}"] = empty[name]
            frequency_rows = []
            for f in case["frequencies_hz"]:
                ref = mie(case_name, case, f, target["phi_deg"])
                legacy = target["sigma_fdtd"][f]
                corr = corrected[f]
                emp = empty_curves[f]
                arrays[f"{key}__legacy_{f:g}"] = legacy
                arrays[f"{key}__corrected_{f:g}"] = corr
                arrays[f"{key}__empty_{f:g}"] = emp
                arrays[f"{key}__reference_{f:g}"] = ref
                frequency_rows.append({
                    "frequency_hz": f,
                    "legacy": angular_error_metrics(legacy, ref, target["phi_deg"]),
                    "empty_subtracted": angular_error_metrics(corr, ref, target["phi_deg"]),
                    "empty_backscatter_dbm": float(10.0 * np.log10(max(emp[360], 1e-300))),
                })
            rows.append({
                "key": key, "case": case_name,
                "contour_margin_lambda": contour_lambda,
                "discretization": disc,
                "max_incident_dft_relative_difference": float(incident_rel),
                "frequencies": frequency_rows,
                "elapsed_seconds": time.time() - tick,
            })
            print(key, f"{rows[-1]['elapsed_seconds']:.1f}s", flush=True)
    archive = output / "currents_and_curves.npz"
    np.savez_compressed(archive, **arrays)
    sources = [protocol_path, ROOT / "src/fdtd2d.py",
               ROOT / "src/fdtd_convergence.py", Path(__file__).resolve()]
    result = {
        "analysis_status": protocol["analysis_status"], "protocol": protocol,
        "rows": rows, "archive_file": archive.name,
        "archive_sha256": sha256(archive),
        "source_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): sha256(p)
                          for p in sources},
        "elapsed_seconds": time.time() - started,
    }
    (output / "results.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(output / "results.json")


if __name__ == "__main__":
    main()
