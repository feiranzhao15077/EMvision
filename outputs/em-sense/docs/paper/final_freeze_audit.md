# Final Freeze Audit

| Audit item | Status | Evidence/source | Action | Requires author review? |
|---|---|---|---|---|
| P 因素角度变量 | WARNING | `src/micro_doppler.py`、`src/cross_generator.py`、`src/recognition_data.py` | 保留“俯仰角”，但确认 beta 的几何定义 | YES |
| 八角点数字 | PASS | `data/factorial_attribution_n20/results.json` | 无修改 | NO |
| Endpoint gain 与 CI | PASS | aggregate.total_gain | 无修改 | NO |
| Shapley 数值及 CI | PASS | aggregate.shapley | 无修改 | NO |
| 条件交互数值 | PASS | aggregate.interactions | 无修改 | NO |
| CGP 数值及 CI | PASS | n=20 aggregate、figure audit | 无修改 | NO |
| v011 种子统计 | PASS | n=20 raw runs、`v011_n20_logits_features.json` | 无修改 | NO |
| 主统计口径 | PASS | bootstrap.repetitions=50000、n=20 seeds | 无修改 | NO |
| 辅助统计口径 | PASS | `src/experiment_protocol.py`、冻结稿 | n=6/n=8 继续使用 Student-t | NO |
| Drude/双程/噪声公式 | PASS | `formula_audit.md` | 无修改 | NO |
| GHz 与 f0/fp 含义 | PASS | n=20 JSON、源码 | f0=10 GHz；fp=9.5 GHz | NO |
| C/G/P 术语 | PASS | final polished + protocol JSON | 统一为信道/生成器家族/参数分布匹配 | NO |
| Shapley 边界 | PASS | 4.3、结论 | 保留顺序平均、非因果、非普适排序边界 | NO |
| 科学边界 | PASS | 4.5、结论 | synthetic、static、无实测、无端到端全波验证 | NO |
| 历史撤回结论回流 | PASS | 全文检索和人工审阅 | 未发现回流 | NO |
| 图1–图7正文功能 | PASS | `figure_role_audit.md`（以当前 Word 图注为准） | 已按 Word 顺序统一图1–图7及首次文字引入 | NO |
| 图前—图后逻辑 | PASS | 3.1–3.4 段落 | 保留问题引入和结果解释 | NO |
| 主线一致性 | PASS | 引言、方法、结果、讨论、结论 | mismatch → C/G/P → factorial → corners → paths → interactions | NO |
| 摘要版本选择 | WARNING | A/B 方案比较 | 推荐 Option A，保留 v011 定性结果；作者可选择 Option B | YES |
| 4.1 科学措辞 | FIXED | final polished 4.1 | 已改为结果层表述 | NO |
| 4.4 因果措辞 | FIXED | final polished 4.4 | 已改为对随机实现具有敏感性 | NO |
| 参考文献[1]–[32] | WARNING | `reference_audit.md` | 3 条已核验，29 条仍需逐条书目确认 | YES |
| 作者信息 | WARNING | `author_info_todo.md` | 等待作者填写 | YES |

## 撤回结论检查

未发现 CST 单站外验成立、深零点已精确收敛、均匀峰值为普遍保守下界、低速旋翼真实形成再入鞘套、v111 为现实性能上限或 Shapley 为物理因素重要性等表述回流。

当前不存在数据冲突、公式错误或结论越界的科学 BLOCKER。仍有角度术语、参考文献逐条核验、作者信息和最终图件/公式视觉检查等冻结前事项。

`FINAL FREEZE AUDIT STATUS = CONDITIONAL PASS`
