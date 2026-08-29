"""Pure functions for the frozen WP3A FDTD convergence audit."""
from __future__ import annotations

import math
import numpy as np

from .constants import C0


def discretization(radius_m, f_peak_hz, cells_per_lambda, time_factor,
                   contour_margin_lambda, pml_cells=12,
                   tf_margin_lambda=2.3, source_offset_lambda=2.0):
    cpl = int(cells_per_lambda)
    ds = C0 / (float(f_peak_hz) * cpl)
    r_cells = int(round(float(radius_m) / ds))
    tf_margin = int(round(float(tf_margin_lambda) * cpl))
    contour_margin = int(round(float(contour_margin_lambda) * cpl))
    source_offset = int(round(float(source_offset_lambda) * cpl))
    half = int(pml_cells) + tf_margin + r_cells + contour_margin + 5
    nx = 2 * half
    nsteps = int(math.ceil(float(time_factor) * nx / 0.99)) + 50
    return {
        "ds_m": ds, "r_cells": r_cells, "effective_radius_m": r_cells * ds,
        "tf_margin_cells": tf_margin,
        "contour_margin_cells": contour_margin,
        "source_offset_cells": source_offset,
        "pml_cells": int(pml_cells), "nx": nx, "ny": nx, "nsteps": nsteps,
    }


def angular_error_metrics(sigma_fdtd, sigma_reference, phi_deg):
    fdtd = np.asarray(sigma_fdtd, dtype=float)
    ref = np.asarray(sigma_reference, dtype=float)
    phi = np.asarray(phi_deg, dtype=float)
    if fdtd.shape != ref.shape or fdtd.shape != phi.shape:
        raise ValueError("FDTD, reference and angle arrays must have equal shapes")
    if np.any(fdtd < 0.0) or np.any(ref < 0.0):
        raise ValueError("cross sections must be non-negative")
    err = np.abs(10.0 * np.log10(
        np.maximum(fdtd, 1e-300) / np.maximum(ref, 1e-300)
    ))
    back = int(np.argmin(np.abs(phi - 180.0)))
    return {
        "median_absolute_error_db": float(np.median(err)),
        "p90_absolute_error_db": float(np.percentile(err, 90.0)),
        "backscatter_absolute_error_db": float(err[back]),
        "fdtd_backscatter_dbm": float(10.0 * np.log10(max(fdtd[back], 1e-300))),
        "reference_backscatter_dbm": float(10.0 * np.log10(max(ref[back], 1e-300))),
    }
