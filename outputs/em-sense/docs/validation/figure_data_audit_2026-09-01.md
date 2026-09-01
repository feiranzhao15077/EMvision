# 投稿图件数据一致性审计（2026-09-01）

## 数据源与核心数值

- 图3–图5读取 `data/factorial_attribution_n20/results.json` 的 `aggregate`。
- 图6读取 `docs/validation/v011_n20_logits_features.json` 的 20 个种子审计结果。
- 图2读取 `data/protocol_controls.json`；图7读取受控信道算子、特征族和 SVM 诊断结果。
- 八角点顺序为 v000、v100、v010、v110、v001、v101、v011、v111；图3使用 n=20 聚合值和 bootstrap 95% CI。
- 图5三阶交互为 0.592531 的均值，显示标注四舍五入为 `0.5925 [0.5260, 0.6620]`。
- 图6共 20 个种子，其中 17 个预测计数为 `[150,0,0]`，Macro-F1=0.1667。

## 本轮发现与修复

图3原绘图代码将 CI 上下界直接传给 Matplotlib 的 `yerr`，误差棒因此被解释为偏差量。已改为传入 `[mean−lower, upper−mean]`，数据源和 CI 数值未改变。

## 图件完整性

- 最终图件数量：7 张 PNG + 7 张 PDF。
- 图1为作者提供的原始 PNG，脚本会保留其内容。
- 图2–图7重新渲染后，文件 manifest、图注和 SHA-256 校验和已同步更新。
- 所有 PNG 均为 RGB/RGBA 栅格图；未发现缺失图、孤儿图或旧图名残留。
