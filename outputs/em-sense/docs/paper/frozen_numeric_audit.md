# 冻结数字逐项核验

正式 source of truth：`data/factorial_attribution_n20/results.json`；汇总核对：`docs/validation/factorial_n20/results_summary.md`；独立复核：`docs/validation/factorial_attribution_verification.json`（status=passed，979 checks，0 failures）。

| Item | Frozen value | Formal source | Status |
|---|---:|---|---|
| v000 | 0.1864 | aggregate.corners.v000.mean | PASS |
| v100 | 0.3769 | aggregate.corners.v100.mean | PASS |
| v010 | 0.2086 | aggregate.corners.v010.mean | PASS |
| v110 | 0.5853 | aggregate.corners.v110.mean | PASS |
| v001 | 0.2039 | aggregate.corners.v001.mean | PASS |
| v101 | 0.2232 | aggregate.corners.v101.mean | PASS |
| v011 | 0.1917 | aggregate.corners.v011.mean | PASS |
| v111 | 0.9897 | aggregate.corners.v111.mean | PASS |
| Endpoint gain | 0.8033 | aggregate.total_gain.mean | PASS |
| Endpoint 95% CI | 0.7729–0.8299 | aggregate.total_gain.bootstrap_ci95 | PASS |
| Shapley C/G/P | 0.3955 / 0.2956 / 0.1122 | aggregate.shapley | PASS |
| Shapley 95% CI | [0.3735,0.4170] / [0.2707,0.3205] / [0.0876,0.1390] | aggregate.shapley.*.bootstrap_ci95 | PASS |
| CG|P=0 / CG|P=1 | 0.1862 / 0.7787 | aggregate.interactions | PASS |
| CP|G=0 / CP|G=1 | −0.1713 / 0.4212 | aggregate.interactions | PASS |
| GP|C=0 / GP|C=1 | −0.0345 / 0.5581 | aggregate.interactions | PASS |
| CGP | 0.5925 | aggregate.third_order / figure audit | PASS |
| CGP 95% CI | 0.5260–0.6620 | aggregate.third_order.bootstrap_ci95 / figure audit | PASS |
| v011 collapse | 17/20 seeds at 0.1667 | aggregate.corners.v011.raw_runs; v011_n20_logits_features.json | PASS |
| v011 prediction count | [150,0,0] | v011_n20_logits_features.json | PASS |
| v011 remaining seeds | 0.3063–0.3513 | results_summary.md and raw runs | PASS |
| Main seeds | n=20 | effective_config.seeds | PASS |
| Bootstrap repetitions | 50,000 | bootstrap.repetitions | PASS |

`NUMERIC AUDIT STATUS = PASS`
