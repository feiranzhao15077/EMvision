import json
from pathlib import Path

import numpy as np

from src.channel_operators import apply_channel_operator
from src.cross_generator import generate_paired_generator_bank, sparse_blade_echo
from src.micro_doppler import rotor_echo
from src.third_generator import segmented_blade_echo

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "docs" / "validation" / "cross_generator_protocol.json"


def config():
    return json.loads(PROTOCOL.read_text(encoding="utf-8"))


def test_sparse_echo_is_deterministic_and_distinct():
    cfg = config()
    t = np.arange(0.0, 0.002, 1.0 / cfg["sample_rate_hz"])
    args = (t, 100.0, 0.08, 3, 80.0, np.deg2rad(50.0), 0.4,
            cfg["carrier_hz"], 20.0)
    first = sparse_blade_echo(*args, np.random.default_rng(44), cfg["sparse_generator"])
    second = sparse_blade_echo(*args, np.random.default_rng(44), cfg["sparse_generator"])
    np.testing.assert_allclose(first[0], second[0])
    np.testing.assert_allclose(first[1], second[1])
    np.testing.assert_allclose(first[2], second[2])
    assert np.array_equal(first[3], second[3])


def test_sparse_parameters_obey_frozen_class_independent_rules():
    cfg = config()
    bank = generate_paired_generator_bank(
        2, 17, 23, cfg, cfg["train_ranges"])
    assert bank["continuous_raw"].shape == (3, 6, 7)
    assert bank["sparse_raw"].shape == (3, 6, 7)
    assert not np.allclose(bank["continuous_raw"], bank["sparse_raw"])
    jitter = cfg["sparse_generator"]["radial_jitter_fraction"]
    nominal = np.asarray(cfg["sparse_generator"]["radial_fractions"])
    for row, label in enumerate(bank["y"]):
        n_blades = int(label + 2)
        assert bank["scatter_active"][row, :n_blades].all()
        assert not bank["scatter_active"][row, n_blades:].any()
        for blade in range(n_blades):
            radial = bank["scatter_positions_fraction"][row, blade]
            assert np.all(np.abs(radial - nominal) <= jitter + 1e-12)
            np.testing.assert_allclose(bank["scatter_weights"][row, blade].mean(), 1.0)
        assert np.all(bank["scatter_weights"][row, n_blades:] == 0)


def test_paired_bank_reproduces_latent_noise_and_scatter_streams():
    cfg = config()
    a = generate_paired_generator_bank(2, 31, 37, cfg, cfg["train_ranges"])
    b = generate_paired_generator_bank(2, 31, 37, cfg, cfg["train_ranges"])
    for key in a:
        np.testing.assert_allclose(a[key], b[key])
    c = generate_paired_generator_bank(2, 31, 41, cfg, cfg["train_ranges"])
    np.testing.assert_allclose(a["latent"], c["latent"])
    np.testing.assert_allclose(a["noise"], c["noise"])
    assert not np.allclose(a["scatter_weights"], c["scatter_weights"])
    assert not np.allclose(a["sparse_raw"], c["sparse_raw"])


def test_segmented_generator_is_deterministic_and_independent_path():
    cfg = config()
    t = np.arange(0.0, 0.002, 1.0 / cfg["sample_rate_hz"])
    args = (t, 100.0, 0.08, 3, 80.0, np.deg2rad(50.0), 0.4,
            cfg["carrier_hz"])
    first = segmented_blade_echo(*args, phase0_deg=20.0, n_segments=17)
    second = segmented_blade_echo(*args, phase0_deg=20.0, n_segments=17)
    np.testing.assert_allclose(first, second)
    assert np.all(np.isfinite(first))
    assert not np.allclose(first, rotor_echo(*args[:7], 0.0, args[7]))


def test_segmented_generator_converges_with_segment_count():
    cfg = config()
    t = np.arange(0.0, 0.001, 1.0 / cfg["sample_rate_hz"])
    args = (t, 100.0, 0.08, 2, 80.0, np.deg2rad(45.0), 0.2,
            cfg["carrier_hz"])
    coarse = segmented_blade_echo(*args, n_segments=33)
    fine = segmented_blade_echo(*args, n_segments=129)
    assert np.linalg.norm(fine - coarse) / np.linalg.norm(fine) < 0.03


def test_segmented_generator_rejects_nonfinite_time_and_parameters():
    args = (np.array([0.0, np.nan]), 100.0, 0.12, 2, 120.0, 0.2, 0.1, 10e9)
    with np.testing.assert_raises(ValueError):
        segmented_blade_echo(*args)


def test_channel_operators_validate_and_preserve_expected_limits():
    x = np.exp(1j * np.linspace(0, 3, 64))
    gain = 0.4 + 0.3j
    assert np.allclose(apply_channel_operator(x, gain, "amplitude_only"), abs(gain) * x)
    assert np.allclose(apply_channel_operator(x, gain, "phase_only"), np.exp(1j * np.angle(gain)) * x)
    with np.testing.assert_raises(ValueError):
        apply_channel_operator(x, gain, "time_varying")
    with np.testing.assert_raises(ValueError):
        apply_channel_operator(np.array([np.nan]), gain, "scalar")
    args = (np.array([0.0]), np.inf, 0.12, 2, 120.0, 0.2, 0.1, 10e9)
    with np.testing.assert_raises(ValueError):
        segmented_blade_echo(*args)
