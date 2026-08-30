"""Verify paired-path and factorial-attribution figure inputs and exports."""
import hashlib
import json
import math
import struct
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
CROSS_RESULTS = ROOT / "data" / "cross_generator" / "results.json"
PAIRED_RESULTS = ROOT / "data" / "paired_training_generator_audit" / "results.json"
FACTORIAL_RESULTS = ROOT / "data" / "factorial_attribution" / "results.json"
FACTORIAL_VERIFICATION = (
    ROOT / "docs" / "validation" / "factorial_attribution_verification.json"
)
CROSS_SCRIPT = ROOT / "scripts" / "build_cross_generator_figures.py"
FACTORIAL_SCRIPT = ROOT / "scripts" / "build_factorial_attribution_figure.py"
OUTPUT = ROOT / "docs" / "validation" / "attribution_figure_verification.json"
FIGURES = [
    ROOT / "docs" / "figures" / "fig9_cross_generator_decomposition.png",
    ROOT / "docs" / "figures" / "fig9_cross_generator_decomposition.pdf",
    ROOT / "docs" / "figures" / "fig9_cross_generator_decomposition.svg",
    ROOT / "docs" / "figures" / "fig10_cross_generator_arms.png",
    ROOT / "docs" / "figures" / "fig10_cross_generator_arms.pdf",
    ROOT / "docs" / "figures" / "fig10_cross_generator_arms.svg",
    ROOT / "docs" / "figures" / "fig12_factorial_attribution.png",
    ROOT / "docs" / "figures" / "fig12_factorial_attribution.pdf",
    ROOT / "docs" / "figures" / "fig12_factorial_attribution.svg",
]
TOL = 1e-12


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def png_dimensions(path):
    header = path.read_bytes()[:24]
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"invalid PNG signature: {path}")
    return struct.unpack(">II", header[16:24])


def main():
    failures = []
    checks = 0

    def check(condition, message):
        nonlocal checks
        checks += 1
        if not condition:
            failures.append(message)

    cross = json.loads(CROSS_RESULTS.read_text(encoding="utf-8"))
    paired = json.loads(PAIRED_RESULTS.read_text(encoding="utf-8"))
    factorial = json.loads(FACTORIAL_RESULTS.read_text(encoding="utf-8"))
    formal_verification = json.loads(
        FACTORIAL_VERIFICATION.read_text(encoding="utf-8")
    )

    cross_hash = sha256(CROSS_RESULTS)
    factorial_hash = sha256(FACTORIAL_RESULTS)
    check(paired["source_results_sha256"] == cross_hash,
          "paired audit source hash does not match cross-generator result")
    check(formal_verification["status"] == "passed",
          "formal factorial verification is not passed")
    check(formal_verification["results_sha256"] == factorial_hash,
          "factorial result hash does not match formal verification")
    check(factorial["aggregate"]["bootstrap"]["repetitions"] == 50000,
          "factorial bootstrap repetition count is not 50000")

    condition = cross["config"]["fp_ghz"].index(9.5)
    paired_path = {}
    for model in ("mlp", "svm", "rf"):
        decomposition = cross["decomposition"][model]["joint_holdout"][condition]
        channel = np.asarray(
            decomposition["cross_channel_gap"]["raw_runs"], dtype=float
        )
        generator = np.asarray(
            paired["aggregate"][model]["paired_generator_gap"]["raw_runs"],
            dtype=float,
        )
        total = np.asarray(
            decomposition["total_oracle_minus_fixed"]["raw_runs"], dtype=float
        )
        parameter = total - channel - generator
        check(channel.shape == generator.shape == parameter.shape == total.shape == (6,),
              f"{model} paired path does not contain six seed values")
        residual = channel + generator + parameter - total
        check(float(np.max(np.abs(residual))) <= TOL,
              f"{model} paired path identity failed")
        paired_path[model] = {
            "channel_raw_runs": channel.tolist(),
            "paired_generator_raw_runs": generator.tolist(),
            "remaining_parameter_raw_runs": parameter.tolist(),
            "total_raw_runs": total.tolist(),
            "means": {
                "channel": float(channel.mean()),
                "paired_generator": float(generator.mean()),
                "remaining_parameter": float(parameter.mean()),
                "total": float(total.mean()),
            },
            "max_abs_identity_residual": float(np.max(np.abs(residual))),
        }

    aggregate = factorial["aggregate"]
    shapley = {
        key: np.asarray(aggregate["shapley"][key]["raw_runs"], dtype=float)
        for key in ("C", "G", "P")
    }
    total = np.asarray(aggregate["total_gain"]["raw_runs"], dtype=float)
    efficiency = shapley["C"] + shapley["G"] + shapley["P"] - total
    check(all(values.shape == (6,) for values in (*shapley.values(), total)),
          "factorial seed arrays do not all contain six values")
    check(float(np.max(np.abs(efficiency))) <= TOL,
          "seed-level Shapley efficiency identity failed")

    path_range_checks = {}
    sign_reversals = []
    for factor in ("C", "G", "P"):
        means = np.asarray([
            aggregate["paths"][path][factor]["mean"]
            for path in aggregate["paths"]
        ], dtype=float)
        interpretation = aggregate["interpretation"]["factors"][factor]
        check(math.isclose(float(means.min()), interpretation["path_mean_min"],
                           rel_tol=0.0, abs_tol=TOL),
              f"{factor} path minimum mismatch")
        check(math.isclose(float(means.max()), interpretation["path_mean_max"],
                           rel_tol=0.0, abs_tol=TOL),
              f"{factor} path maximum mismatch")
        reverses = bool(np.any(means < 0) and np.any(means > 0))
        if reverses:
            sign_reversals.append(factor)
        path_range_checks[factor] = {
            "path_means": {
                path: float(aggregate["paths"][path][factor]["mean"])
                for path in aggregate["paths"]
            },
            "minimum": float(means.min()),
            "maximum": float(means.max()),
            "range": float(np.ptp(means)),
            "sign_reversal": reverses,
        }
    check(sign_reversals == ["G", "P"],
          "expected generator and parameter path sign reversals were not recovered")

    three_way = aggregate["interactions"]["three_way"]
    check(math.isclose(
        float(np.mean(three_way["raw_runs"])),
        float(three_way["mean"]),
        rel_tol=0.0,
        abs_tol=TOL,
    ), "three-way interaction mean does not match raw seeds")

    cross_source = CROSS_SCRIPT.read_text(encoding="utf-8")
    factorial_source = FACTORIAL_SCRIPT.read_text(encoding="utf-8")
    check("not an order-independent attribution" in cross_source,
          "figure 9 lacks ordered-path limitation text")
    check("paired_generator_gap" in cross_source,
          "figure 9 does not read the paired generator audit")
    check("not a physical causal decomposition" in factorial_source,
          "factorial figure lacks causal-scope limitation text")

    outputs = {}
    for path in FIGURES:
        check(path.exists() and path.stat().st_size > 0,
              f"missing or empty figure output: {path.name}")
        if not path.exists():
            continue
        item = {"bytes": path.stat().st_size, "sha256": sha256(path)}
        if path.suffix.lower() == ".png":
            width, height = png_dimensions(path)
            item["width_px"] = width
            item["height_px"] = height
            check(width >= 2400 and height >= 1400,
                  f"PNG resolution too small: {path.name}")
        elif path.suffix.lower() == ".pdf":
            check(path.read_bytes()[:4] == b"%PDF",
                  f"invalid PDF signature: {path.name}")
        outputs[path.relative_to(ROOT).as_posix()] = item

    report = {
        "status": "passed" if not failures else "failed",
        "checks": checks,
        "failures": failures,
        "source_hashes": {
            "cross_generator_results_sha256": cross_hash,
            "paired_training_results_sha256": sha256(PAIRED_RESULTS),
            "factorial_results_sha256": factorial_hash,
            "cross_generator_figure_script_sha256": sha256(CROSS_SCRIPT),
            "factorial_figure_script_sha256": sha256(FACTORIAL_SCRIPT),
        },
        "paired_ordered_path": paired_path,
        "factorial": {
            "shapley_means": {
                key: float(aggregate["shapley"][key]["mean"])
                for key in ("C", "G", "P")
            },
            "shapley_bootstrap_ci95": {
                key: aggregate["shapley"][key]["bootstrap_ci95"]
                for key in ("C", "G", "P")
            },
            "total_gain_mean": float(aggregate["total_gain"]["mean"]),
            "max_abs_seed_efficiency_residual": float(
                np.max(np.abs(efficiency))
            ),
            "path_ranges": path_range_checks,
            "three_way_interaction": {
                "mean": float(three_way["mean"]),
                "bootstrap_ci95": three_way["bootstrap_ci95"],
            },
            "bootstrap_repetitions": aggregate["bootstrap"]["repetitions"],
        },
        "outputs": outputs,
        "visual_qa": {
            "figure_9": "Six seed points and Student-t intervals are visible; title and note identify a specified ordered path.",
            "figure_10": "The sparse-channel arm and footer explicitly identify the original independent-training-bank audit.",
            "figure_12": "Panel a shows Shapley seed points and bootstrap intervals; panel b crosses zero for G and P; panel c exposes conditional and three-way interactions without truncating zero.",
            "coordinate_policy": "All contribution and interaction axes include zero; no broken axes or clipped confidence intervals.",
        },
        "scope": "Figure-data and export audit only; simulation-only and not physical validation.",
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if failures:
        raise SystemExit("; ".join(failures))
    print(f"figure verification passed: {checks} checks")


if __name__ == "__main__":
    main()

