"""Controlled channel operators for separating attenuation and waveform effects."""
import numpy as np


def apply_channel_operator(signal, gain, kind, *, modulation=None):
    """Apply a deterministic operator to a complex baseband signal.

    Operators intentionally act on the clean signal before receiver noise is
    added. Frequency-selective and time-varying modes preserve the RMS gain of
    the supplied scalar gain, making comparisons interpretable.
    """
    x = np.asarray(signal, dtype=complex)
    if x.ndim != 1 or not np.all(np.isfinite(x)):
        raise ValueError("signal must be a finite one-dimensional array")
    gain = complex(gain)
    if not np.isfinite(gain.real) or not np.isfinite(gain.imag):
        raise ValueError("gain must be finite")
    if kind == "amplitude_only":
        out = abs(gain) * x
    elif kind == "phase_only":
        out = np.exp(1j * np.angle(gain)) * x
    elif kind == "scalar":
        out = gain * x
    elif kind == "frequency_selective":
        f = np.fft.fftfreq(len(x))
        profile = np.exp(-0.5 * (f / 0.18) ** 2)
        profile /= np.sqrt(np.mean(profile**2))
        out = np.fft.ifft(np.fft.fft(x) * (abs(gain) * profile))
    elif kind == "time_varying":
        if modulation is None:
            raise ValueError("modulation is required for time_varying")
        m = np.asarray(modulation, dtype=float)
        if m.shape != x.shape or not np.all(np.isfinite(m)):
            raise ValueError("modulation must match signal and be finite")
        out = abs(gain) * (1.0 + 0.3 * m) * np.exp(1j * np.angle(gain)) * x
    else:
        raise ValueError("unknown channel operator: " + str(kind))
    if not np.all(np.isfinite(out)):
        raise ValueError("operator produced nonfinite output")
    return out
