"""Run a compact paired channel-operator classification matrix."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.channel_operators import apply_channel_operator
from src.constants import C0
from src.experiment_protocol import receiver_sigma
from src.micro_doppler import rotor_echo
from src.recognition_data import extract_features
from src.robustness_diagnostics import classification_metrics
from src.robustness_generalization import fit_baseline, predict_baseline

PROTO = json.loads((ROOT / "docs/validation/channel_operator_protocol.json").read_text(encoding="utf-8"))
OUT = ROOT / "data/channel_operator_matrix"
OPS = ("scalar", "amplitude_only", "phase_only", "frequency_selective", "time_varying")


def bank(npc, seed, gain, operator):
    rng = np.random.default_rng(seed)
    fs, duration, carrier = 200000.0, 0.02, 9.5e9
    t = np.arange(0.0, duration, 1.0 / fs)
    sigma = receiver_sigma(10.0)
    x, y = [], []
    for label in np.repeat(np.arange(3), npc):
        clean = rotor_echo(t, 100.0, 0.08, int(label + 2), 90.0, np.pi / 4, 0.2, 0.0, carrier)
        modulation = np.sin(2 * np.pi * 50.0 * t + 0.3)
        signal = apply_channel_operator(clean, gain, operator, modulation=modulation)
        noise = sigma * (rng.standard_normal(len(t)) + 1j * rng.standard_normal(len(t)))
        x.append(extract_features(signal + noise, fs))
        y.append(label)
    return np.asarray(x), np.asarray(y)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "results.json"
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite frozen result: {path}")
    gain = 10 ** (-18.22198362224324 / 20.0) * np.exp(1j * 0.4)
    runs = []
    for seed in PROTO["seeds"]:
        train_x, train_y = bank(200, 10000 + seed, gain, "scalar")
        fitted = fit_baseline(train_x, train_y, "mlp", seed,
                              {"models": {"mlp": {"hidden": 32, "lr": 0.08, "epochs": 200, "batch": 32}}})
        metrics = {}
        for operator in OPS:
            test_x, test_y = bank(50, 20000 + seed, gain, operator)
            metrics[operator] = classification_metrics(test_y, predict_baseline(fitted, test_x))
        runs.append({"seed": seed, "metrics": metrics})
        print("channel operator seed", seed, flush=True)
    summary = {op: {m: float(np.mean([r["metrics"][op][m] for r in runs])) for m in ("macro_f1", "accuracy")} for op in OPS}
    path.write_text(json.dumps({"status": "complete", "protocol": PROTO, "runs": runs, "summary": summary}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    main()
