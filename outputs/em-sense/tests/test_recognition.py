# -*- coding: utf-8 -*-
"""微多普勒目标识别：数据集/划分/标准化 + 纯 NumPy MLP 冒烟测试。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.recognition import MLP, SoftmaxRegression, accuracy, confusion_matrix
from src.recognition_data import (
    generate_dataset, standardize, train_test_split,
)


def test_dataset_split_standardize():
    X, y, meta = generate_dataset(30, seed=3)
    assert X.shape == (90, 7)
    assert y.shape == (90,)
    assert set(np.unique(y)) == {0, 1, 2}
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=1)
    assert len(Xtr) + len(Xte) == 90
    Xs, Xts, _ = standardize(Xtr, Xte)
    assert abs(Xs.mean()) < 1e-10
    assert abs(Xs.std(axis=0) - 1.0).max() < 1e-6


def test_mlp_classifies_blade_count():
    X, y, _ = generate_dataset(50, seed=0)
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.25, seed=2)
    Xtr, Xte, _ = standardize(Xtr, Xte)
    model = MLP(3, hidden=32, lr=0.08, epochs=200, batch=32,
                seed=0).fit(Xtr, ytr, Xte, yte)
    acc = accuracy(yte, model.predict(Xte))
    assert acc >= 0.80, acc
    cm = confusion_matrix(yte, model.predict(Xte), 3)
    assert cm.sum() == len(yte)


def test_softmax_baseline():
    X, y, _ = generate_dataset(40, seed=1)
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.25, seed=2)
    Xtr, Xte, _ = standardize(Xtr, Xte)
    model = SoftmaxRegression(3, lr=0.3, epochs=200, batch=32,
                              seed=0).fit(Xtr, ytr)
    assert accuracy(yte, model.predict(Xte)) >= 0.80


def test_receiver_noise_is_independent_of_signal_power():
    from src.recognition_data import add_noise
    a = np.ones(4096, dtype=complex)
    b = 100 * a
    n1 = add_noise(a, 10, np.random.default_rng(9)) - a
    n2 = add_noise(b, 10, np.random.default_rng(9)) - b
    assert np.allclose(n1, n2, rtol=0, atol=1e-13)


def test_stratified_split_no_overlap():
    X = np.arange(150)[:, None]
    y = np.repeat(np.arange(3), 50)
    a, b, c, d = train_test_split(X, y, seed=2)
    assert np.array_equal(np.bincount(b), [40, 40, 40])
    assert np.array_equal(np.bincount(d), [10, 10, 10])
    assert not set(a[:, 0]) & set(c[:, 0])


def test_run_uncertainty_uses_sample_sd_and_t():
    from src.experiment_protocol import sample_sd, mean_ci95
    values = np.arange(6, dtype=float)
    sd = sample_sd(values)
    assert np.isclose(sd, np.std(values, ddof=1))
    interval = mean_ci95(values.mean(), sd, 6)
    assert np.isclose(interval[1]-values.mean(), 2.5705818356*sd/np.sqrt(6))


def test_rms_normalization_uses_only_observation_and_handles_zero():
    from src.robustness_diagnostics import rms_normalize
    from src.recognition_data import extract_features
    rng = np.random.default_rng(12)
    observed = rng.normal(size=2048) + 1j * rng.normal(size=2048)
    normalized = rms_normalize(observed)
    assert np.isclose(np.mean(np.abs(normalized)**2), 1.0)
    for gain in (0.01, 1e-250, 1000 * np.exp(0.4j)):
        assert np.allclose(extract_features(rms_normalize(gain * observed)),
                           extract_features(normalized), atol=1e-10)
    assert np.array_equal(rms_normalize(np.zeros(8)), np.zeros(8))
    for bad in ([], [np.nan], [[1, 2]]):
        try:
            rms_normalize(bad)
        except ValueError:
            continue
        raise AssertionError("invalid normalization input accepted")


def test_diagnostic_bank_matches_legacy_and_pairs_noise():
    import json
    from pathlib import Path
    from src.robustness_diagnostics import generate_bank
    from scripts.demo_sheath_microdoppler import _gen_sheath_set
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / "docs/validation/robustness_stage1_protocol.json").read_text())
    config["fp_ghz"] = [0.0, 9.5]
    bank = generate_bank(2, 7, config, augmentation_seed=5007, include_scaled=True)
    for ci, fp in enumerate(config["fp_ghz"]):
        x, y = _gen_sheath_set(2, fp, 2.4, seed=7)
        assert np.array_equal(bank["y"], y)
        assert np.allclose(bank["raw"][ci], x, rtol=1e-12, atol=1e-12)
        assert np.allclose(bank["scaled_rms"][ci], bank["rms"][0], atol=1e-10)
    again = generate_bank(2, 7, config, augmentation_seed=5008)
    assert np.array_equal(bank["raw"], again["raw"])
    assert np.array_equal(bank["latent"], again["latent"])
    assert not np.array_equal(bank["aug_attenuation_db"], again["aug_attenuation_db"])
    assert bank["aug_raw"].shape == bank["raw"][0].shape
    noise = generate_bank(2, 7, config, augmentation_seed=5007, signal_gain=0)
    assert np.array_equal(noise["raw"][0], noise["raw"][1])
    assert np.array_equal(noise["raw"][0], noise["aug_raw"])
    assert np.array_equal(noise["noise_raw"], bank["noise_raw"])


def test_frozen_diagnostic_model_does_not_fit_test_statistics():
    from src.robustness_diagnostics import fit_frozen
    rng = np.random.default_rng(10)
    x = rng.normal(size=(30, 7))
    y = np.repeat(np.arange(3), 10)
    cols = [0, 1, 4, 5, 6]
    fitted = fit_frozen(x, y, 0, dict(hidden=4, epochs=3, batch=10, lr=.08), cols)
    before = fitted.digest()
    fitted.predict(1e3 * x)
    assert fitted.digest() == before
    assert np.array_equal(fitted.mean, x[:, cols].mean(axis=0))
    assert np.array_equal(fitted.sd, x[:, cols].std(axis=0) + 1e-12)


def test_macro_f1_distinguishes_single_class_collapse():
    from src.robustness_diagnostics import classification_metrics
    y = np.repeat(np.arange(3), 2)
    metrics = classification_metrics(y, np.zeros(6, dtype=int))
    assert np.isclose(metrics["accuracy"], 1/3)
    assert np.isclose(metrics["macro_f1"], 1/6)
    assert metrics["recall"] == [1., 0., 0.]
    assert classification_metrics(y, y)["macro_f1"] == 1.


def test_generalization_domains_preserve_pairing_and_holdout_ranges():
    import json
    from pathlib import Path
    from src.robustness_diagnostics import generate_bank
    from src.robustness_generalization import generate_domain_bank
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / "docs/validation/robustness_stage2_protocol.json").read_text())
    original = dict(rotation_hz=[60., 120.], length_m=[.05, .12], beta_deg=[30., 90.])
    old = generate_bank(2, 9, config, augmentation_seed=19)
    new = generate_domain_bank(2, 9, config, original, augmentation_seed=19)
    for key in ("raw", "rms", "y", "latent", "noise_raw", "aug_raw", "sample_snr_db"):
        assert np.allclose(old[key], new[key], atol=1e-12, rtol=1e-12), key
    base = generate_domain_bank(2, 10, config, config["train_ranges"])
    for name, override in config["test_domains"].items():
        ranges = dict(config["train_ranges"], **override)
        bank = generate_domain_bank(2, 10, config, ranges)
        assert np.array_equal(base["noise_raw"], bank["noise_raw"])
        assert np.array_equal(base["latent"][:, 4:], bank["latent"][:, 4:])
        for key, column, factor in (("rotation_hz", 1, 1), ("length_m", 2, 1), ("beta_deg", 3, 180/np.pi)):
            values = bank["latent"][:, column]*factor
            assert np.all(values >= ranges[key][0]) and np.all(values <= ranges[key][1])
            if key in override:
                assert ranges[key][0] > config["train_ranges"][key][1]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_") and callable(test):
            test()
    print("recognition tests passed")
