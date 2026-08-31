"""Independent segmented-blade rotor generator for robustness checks.

This implementation intentionally does not call ``rotor_echo`` or the sparse
generator.  Each blade is approximated by equal-length midpoint segments and
the segment returns are summed explicitly, providing a third code path for
generator-sensitivity experiments.
"""
import numpy as np

from .constants import C0


def segmented_blade_echo(t, r_n, blade_len, n_blades, f_rot, beta, alpha,
                         carrier_hz, phase0_deg=0.0, n_segments=17):
    """Return a midpoint-segment quadrature approximation of blade echo."""
    if n_segments < 2 or int(n_segments) != n_segments:
        raise ValueError("n_segments must be an integer >= 2")
    if blade_len <= 0 or carrier_hz <= 0 or n_blades < 1:
        raise ValueError("invalid blade or carrier parameters")
    t = np.asarray(t, dtype=float)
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
