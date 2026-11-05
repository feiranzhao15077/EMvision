# Key results

_EMvision 核心结果与可复核证据文件的对应表。表中只列入已有结果，不新增实验。_

---

## 📊 Results → evidence

| Conclusion | Evidence | Location |
| --- | --- | --- |
| 固定测试域上的主问题是训练域匹配组合，而不是单一路径增量 | 冻结论文明确将 C/G/P 定义为三类二元训练域因素，并固定测试端 | [`manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md)；[`results.json`](../../data/factorial_attribution_n20/results.json) |
| n=20 八角点存在非单调组合效应 | `v000/v100/v010/v110/v001/v101/v011/v111` 均值为 `0.1864/0.3769/0.2086/0.5853/0.2039/0.2232/0.1917/0.9897` | [`manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md)；[`图4_n20八角点结果_中文修正版.png`](../figures/undergrad_sample/图4_n20八角点结果_中文修正版.png) |
| 完整匹配相对未匹配基线的端点增益为 `0.8033` | 95% paired seed-block bootstrap CI `[0.7729, 0.8299]` | [`factorial_attribution_n20_verification.json`](../validation/factorial_attribution_n20_verification.json)；[`图4_n20八角点结果_中文修正版.png`](../figures/undergrad_sample/图4_n20八角点结果_中文修正版.png) |
| 单因素边际依赖加入顺序 | 六条路径的 C/G/P 边际极差为 `0.7787/0.7787/0.5581` | [`manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md)；[`图5_六路径与条件交互_合并_中文修正版.png`](../figures/undergrad_sample/图5_六路径与条件交互_合并_中文修正版.png) |
| Shapley 只能作为六路径的顺序平均摘要 | C/G/P 顺序平均为 `0.3955/0.2956/0.1122`，不解释为物理因果或普适排序 | [`manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md)；[`图5_六路径与条件交互_合并_中文修正版.png`](../figures/undergrad_sample/图5_六路径与条件交互_合并_中文修正版.png) |
| 条件交互随第三因素水平改变 | `CP|G=0` 为 `−0.1713`，`CP|G=1` 为 `0.4212`；`CGP=0.5925`，95% CI `[0.5260, 0.6620]` | [`manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md)；[`图5_六路径与条件交互_合并_中文修正版.png`](../figures/undergrad_sample/图5_六路径与条件交互_合并_中文修正版.png) |
| v011 是高概率且种子依赖的塌缩候选 | 20 个种子中 17 个为单类预测、Macro-F1 `0.1667`；3 个种子部分恢复至 `0.3063–0.3513` | [`v011_n20_logits_features.md`](../validation/v011_n20_logits_features.md)；[`图6_v011异常审计_中文修正版.png`](../figures/undergrad_sample/图6_v011异常审计_中文修正版.png) |
| v011 异常不能由简单数据非法值直接解释 | 训练标签均衡、未发现 NaN/Inf 或近零尺度特征；逐种子 logits 与特征统计已保存 | [`v011_n20_logits_features.md`](../validation/v011_n20_logits_features.md)；[`v011_n20_logits_features.json`](../validation/v011_n20_logits_features.json) |
| 负对照接近三分类机会水平 | 纯噪声 `32.4±2.2%`，标签置乱 `31.9±8.4%`，机会水平 `33.33%` | [`证据链核对表.md`](../证据链核对表.md)；[`protocol_controls.json`](../../data/protocol_controls.json) |
| 主结果是当前模型协议下的条件性证据 | 跨分类器、生成器、特征族和受控信道算子仅作为稳健性诊断，未改变主估计对象 | [`manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md)；[`图7_稳健性诊断_中文修正版.png`](../figures/undergrad_sample/图7_稳健性诊断_中文修正版.png) |
| 复核资产已保存 | n=20 验证文件报告 `status: passed`、`checks=2945`、`failures=[]`；工程测试记录为 92 项通过 | [`factorial_attribution_n20_verification.json`](../validation/factorial_attribution_n20_verification.json)；[`test_results.json`](../validation/test_results.json) |

## 🧭 How to read the evidence

1. 先看冻结论文中的问题、协议和数值定义。
2. 再看 `data/factorial_attribution_n20/results.json` 和验证 JSON，确认结果来源及哈希。
3. 最后用图4–图7快速展示角点、路径、交互、异常和稳健性边界。
4. FDTD、PO、HRRP、CST 等支线只能按补充诊断或历史审计阅读，不能替代主 C/G/P 证据链。
