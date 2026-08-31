"""Independent segmented-blade rotor generator for robustness checks.

This implementation intentionally does not call ``rotor_echo`` or the sparse
generator.  Each blade is approximated by equal-length midpoint segments and
the segment returns are summed explicitly, providing a third code path for
generator-sensitivity experiments.
"""
import numpy as np

from .constants import C0
from .cross_generator import sparse_blade_echo
from .experiment_protocol import receiver_sigma
from .recognition_data import extract_features
from .robustness_diagnostics import channel_gains


def segmented_blade_echo(t, r_n, blade_len, n_blades, f_rot, beta, alpha,
                         carrier_hz, phase0_deg=0.0, n_segments=17):
    """Return a midpoint-segment quadrature approximation of blade echo."""
    if n_segments < 2 or int(n_segments) != n_segments:
        raise ValueError("n_segments must be an integer >= 2")
    if blade_len <= 0 or carrier_hz <= 0 or n_blades < 1:
        raise ValueError("invalid blade or carrier parameters")
    t = np.asarray(t, dtype=float)
    if not np.all(np.isfinite(t)):
        raise ValueError("t must contain only finite values")
    if not np.isfinite([r_n, blade_len, n_blades, f_rot, beta, alpha,
                        carrier_hz, phase0_deg]).all():
        raise ValueError("echo parameters must be finite")
    lam = C0 / float(carrier_hz)
    fractions = (np.arange(int(n_segments), dtype=float) + 0.5) / n_segments
    echo = np.zeros(t.shape, dtype=complex)
    weight = float(blade_len) / n_segments
    for blade in range(int(n_blades)):
        phase = np.deg2rad(float(phase0_deg) + 360.0 * blade / n_blades)
        p = np.sin(beta) * np.cos(2.0 * np.pi * f_rot * t + phase + alpha)
        for fraction in fractions:
            echo += weight * np.exp(-1j * 4.0 * np.pi
                                     * (r_n + blade_len * fraction * p) / lam)
    return echo


def generate_paired_third_bank(n_per_class, seed, scatter_seed, config, ranges):
    """Generate paired segmented/sparse feature banks for the third-path test."""
    rng = np.random.default_rng(seed)
    scatter_rng = np.random.default_rng(scatter_seed)
    fs = float(config["sample_rate_hz"])
    t = np.arange(0.0, float(config["duration_s"]), 1.0 / fs)
    gains = channel_gains(config)
    n = 3 * n_per_class
    result = {
        "segmented_raw": np.empty((len(gains), n, 7)),
        "sparse_raw": np.empty((len(gains), n, 7)),
        "y": np.repeat(np.arange(3), n_per_class),
        "latent": np.empty((n, 7)),
        "noise": np.empty((n, len(t)), dtype=complex),
    }
    sigma = receiver_sigma(config["reference_snr_db"])
    for row, label in enumerate(result["y"]):
        nb = int(label + 2)
        rotation = float(rng.uniform(*ranges["rotation_hz"]))
        length = float(rng.uniform(*ranges["length_m"]))
        beta = float(rng.uniform(*np.deg2rad(ranges["beta_deg"])))
        alpha = float(rng.uniform(0, 2 * np.pi))
        distance = float(rng.uniform(50, 200))
        phase = float(rng.uniform(0, 360))
        segmented = segmented_blade_echo(t, distance, length, nb, rotation,
                                         beta, alpha, config["carrier_hz"], phase)
        sparse, _, _, _ = sparse_blade_echo(
            t, distance, length, nb, rotation, beta, alpha,
            config["carrier_hz"], phase, scatter_rng, config["sparse_generator"])
        noise = sigma * (rng.standard_normal(len(t)) + 1j * rng.standard_normal(len(t)))
        result["latent"][row] = nb, rotation, length, beta, alpha, distance, phase
        result["noise"][row] = noise
        for ci, gain in enumerate(gains):
            result["segmented_raw"][ci, row] = extract_features(gain * segmented + noise, fs)
            result["sparse_raw"][ci, row] = extract_features(gain * sparse + noise, fs)
    for name, array in result.items():
        if not np.all(np.isfinite(array)):
            raise ValueError("nonfinite generated array: " + name)
    return result
