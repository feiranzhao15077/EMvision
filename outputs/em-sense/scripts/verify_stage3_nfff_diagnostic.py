"""Independent current-to-far-field replay for the NFFF diagnosis."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.constants import C0, ETA0
from src.fdtd_convergence import angular_error_metrics
from src.mie_cylinder import mie_pec_cylinder_rcs, mie_plasma_cylinder_rcs


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def close(a, b):
    return bool(np.isclose(a, b, atol=1e-11, rtol=1e-11))


def far_field(phi_deg, xc, yc, ds, Einc, J, Mx, My, frequencies):
    phi = np.deg2rad(phi_deg)
    out = {}
    for i, f in enumerate(frequencies):
        k = 2.0 * np.pi * f / C0
        phase = np.exp(-1j * k * (
            xc[:, None] * np.cos(phi)[None, :]
            + yc[:, None] * np.sin(phi)[None, :]))
        q = J[:, i, None] + (
            Mx[:, i, None] * np.sin(phi)[None, :]
            - My[:, i, None] * np.cos(phi)[None, :]) / ETA0
        integral = np.sum(q * phase * ds, axis=0)
        out[f] = ((k / 4.0) * ETA0 ** 2 * abs(integral) ** 2
                  / abs(Einc[i]) ** 2)
    return out


def verify(path):
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    failures, checks = [], 0

    def check(condition, name):
        nonlocal checks
        checks += 1
        if not condition:
            failures.append(name)

    protocol_path = ROOT / "docs/validation/simulation_only_stage3_nfff_diagnostic_protocol.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    check(data["protocol"] == protocol, "embedded protocol")
    archive_path = path.parent / data["archive_file"]
    check(sha256(archive_path) == data["archive_sha256"], "archive hash")
    for rel, digest in data["source_sha256"].items():
        check(sha256(ROOT / rel) == digest, f"source hash {rel}")
    check(len(data["rows"]) == 4, "row count")
    bank = np.load(archive_path, allow_pickle=False)
    for row in data["rows"]:
        key, case_name = row["key"], row["case"]
        case = protocol["selected_cases"][case_name]
        phi = bank[f"{key}__phi_deg"]
        xc = bank[f"{key}__target_xc"]
        yc = bank[f"{key}__target_yc"]
        for name in ("xc", "yc"):
            check(np.array_equal(bank[f"{key}__target_{name}"],
                                 bank[f"{key}__empty_{name}"]),
                  f"{key} coordinate {name}")
        target_inc = bank[f"{key}__target_E_inc_ph"]
        empty_inc = bank[f"{key}__empty_E_inc_ph"]
        incident_rel = np.max(abs(target_inc - empty_inc)
                              / np.maximum(abs(target_inc), 1e-300))
        check(close(incident_rel, row["max_incident_dft_relative_difference"]),
              f"{key} incident agreement")
        target = far_field(
            phi, xc, yc, row["discretization"]["ds_m"], target_inc,
            bank[f"{key}__target_J_ph"], bank[f"{key}__target_Mx_ph"],
            bank[f"{key}__target_My_ph"], case["frequencies_hz"])
        empty = far_field(
            phi, xc, yc, row["discretization"]["ds_m"], target_inc,
            bank[f"{key}__empty_J_ph"], bank[f"{key}__empty_Mx_ph"],
            bank[f"{key}__empty_My_ph"], case["frequencies_hz"])
        corrected = far_field(
            phi, xc, yc, row["discretization"]["ds_m"], target_inc,
            bank[f"{key}__target_J_ph"] - bank[f"{key}__empty_J_ph"],
            bank[f"{key}__target_Mx_ph"] - bank[f"{key}__empty_Mx_ph"],
            bank[f"{key}__target_My_ph"] - bank[f"{key}__empty_My_ph"],
            case["frequencies_hz"])
        for stored in row["frequencies"]:
            f = stored["frequency_hz"]
            for name, curve in (("legacy", target[f]), ("empty", empty[f]),
                                ("corrected", corrected[f])):
                check(np.allclose(bank[f"{key}__{name}_{f:g}"], curve,
                                  atol=1e-12, rtol=1e-12),
                      f"{key} {f:g} {name} curve")
            k0a = 2.0 * np.pi * f / C0 * case["radius_m"]
            if case_name == "pec":
                ref = mie_pec_cylinder_rcs(k0a, phi, radius=case["radius_m"])
            else:
                ref = mie_plasma_cylinder_rcs(
                    k0a, 2.0 * np.pi * f,
                    2.0 * np.pi * case["plasma_frequency_hz"],
                    2.0 * np.pi * case["collision_frequency_hz"],
                    phi, radius=case["radius_m"])
            check(np.allclose(bank[f"{key}__reference_{f:g}"], ref,
                              atol=1e-12, rtol=1e-12),
                  f"{key} {f:g} reference")
            for label, curve in (("legacy", target[f]),
                                 ("empty_subtracted", corrected[f])):
                replay = angular_error_metrics(curve, ref, phi)
                for metric, value in replay.items():
                    check(close(stored[label][metric], value),
                          f"{key} {f:g} {label} {metric}")
            empty_db = 10.0 * np.log10(max(empty[f][360], 1e-300))
            check(close(stored["empty_backscatter_dbm"], empty_db),
                  f"{key} {f:g} empty backscatter")
    return {"checks": checks, "failures": failures,
            "results_sha256": sha256(path)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path", nargs="?", default="data/simulation_only_stage3_nfff_diagnostic/results.json")
    parser.add_argument("--record", default="docs/validation/simulation_only_stage3_nfff_diagnostic_verification.json")
    args = parser.parse_args()
    result = verify(ROOT / args.path)
    record = ROOT / args.record
    record.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"NFFF_DIAGNOSTIC checks={result['checks']} failures={len(result['failures'])}")
    if result["failures"]:
        raise SystemExit("\n".join(result["failures"][:20]))


if __name__ == "__main__":
    main()
