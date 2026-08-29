import numpy as np

from scripts.run_adaptation_gap_decomposition import (
    nullable_summary,
    seed_decomposition,
)


def _metric(value):
    return {"accuracy": value, "macro_f1": value}


def _run(fixed=0.30, augmented=0.60, channel=0.70, oracle=0.80,
         permuted=0.35, noise=0.32):
    arms = {
        "source_fixed": {"joint_holdout": [_metric(fixed)]},
        "fixed_augmented": {"joint_holdout": [_metric(augmented)]},
        "channel_adapted": {"joint_holdout": [_metric(channel)]},
        "full_oracle": {"joint_holdout": [_metric(oracle)]},
        "permuted_source": {"joint_holdout": [_metric(permuted)]},
    }
    return {
        "metrics": {"mlp": arms},
        "noise_metrics": {"mlp": {"joint_holdout": _metric(noise)}},
    }


def _config():
    return {
        "chance_macro_f1": 1 / 3,
        "recovery_denominator_min_abs": 0.05,
    }


def test_decomposition_uses_conservative_baseline_and_paired_differences():
    result = seed_decomposition(
        _run(), "mlp", "joint_holdout", 0, _config()
    )
    assert np.isclose(result["channel_gap"], 0.40)
    assert np.isclose(result["parameter_gap"], 0.10)
    assert np.isclose(result["conservative_baseline"], 0.35)
    assert np.isclose(result["empirical_learnability"], 0.45)
    assert np.isclose(result["augmentation_recovery"], 0.60)


def test_recovery_is_undefined_for_small_oracle_gap():
    result = seed_decomposition(
        _run(fixed=0.78, augmented=0.79, channel=0.80, oracle=0.82),
        "mlp", "joint_holdout", 0, _config()
    )
    assert result["augmentation_recovery"] is None


def test_recovery_is_not_clipped():
    harmful = seed_decomposition(
        _run(fixed=0.30, augmented=0.20, oracle=0.80),
        "mlp", "joint_holdout", 0, _config()
    )
    above_oracle = seed_decomposition(
        _run(fixed=0.30, augmented=0.90, oracle=0.80),
        "mlp", "joint_holdout", 0, _config()
    )
    assert harmful["augmentation_recovery"] < 0
    assert above_oracle["augmentation_recovery"] > 1


def test_nullable_summary_preserves_invalid_runs():
    result = nullable_summary([None, 0.5])
    assert result == {
        "raw_runs": [None, 0.5],
        "valid_n": 1,
        "mean": None,
        "sample_sd": None,
        "ci95": None,
    }
