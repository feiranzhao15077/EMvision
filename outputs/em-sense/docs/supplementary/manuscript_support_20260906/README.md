# 论文补充材料索引（2026-09-06）

本目录服务于《等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性》的后续修订与答辩准备。本轮只补仓库材料，没有修改 Word。

## 已补材料

| 文件 | 作用 | 当前结论 |
|---|---|---|
| `factorial_n20_audit.md` | 说明 n=20 全因子结果、独立重放范围和证据边界 | 2,945 项检查通过；属于事后重放核验，不构成预注册证明 |
| `n20_effective_protocol.json` | 固化 n=20 实际执行参数及来源哈希 | 20 个 seed、每类 200 训练/50 测试、固定 150 条目标测试记录 |
| `beta_geometry_and_feature_definitions.md` | 明确 beta 几何定义和七维特征口径 | beta 是视线与旋转轴夹角；代码中的 `sin(beta)` 与该定义一致 |
| `reference_verification.md` | 逐条记录 32 条参考文献的证据状态 | 32 条均找到可核查记录；[15] 作者缩写必须修正，多条建议补 DOI |
| `citation_coverage.md` | 核对正文引用编号覆盖 | [1]–[32] 均在正文出现；数值向量 `[150,0,0]` 已排除为非引用 |
| `evidence_gaps_and_acquisition_plan.md` | 列出不能靠文字补出来的外部证据 | 实测雷达/全波或 CST 独立数据仍缺，不能写成已完成验证 |
| `author_submission_metadata_template.md` | 收集投稿必须由作者填写的信息 | 作者、单位、基金、通讯作者等保留空栏，禁止猜填 |
| `word_baseline.json` | 锁定本轮 Word 基线 | SHA-256 可用于证明本轮未改 Word |
| `local_pdf_evidence.json` | 保存本地全文首页/前页抽取与文件哈希 | 支撑中文文献题名、作者、学位/出版信息核对 |
| `reference_candidates.json` | 保存 Crossref 初筛结果 | 仅是检索候选，不可直接视为已核验记录 |

## 使用顺序

1. 先读 `evidence_gaps_and_acquisition_plan.md`，决定论文只能声称到哪一步。
2. 修改正文前读 `beta_geometry_and_feature_definitions.md` 和 `factorial_n20_audit.md`，统一方法、结果和局限性表述。
3. 修改参考文献时按 `reference_verification.md` 的“拟修字段”逐项处理。
4. 投稿前由作者填写 `author_submission_metadata_template.md`，然后再进入 Word 终修。

## 冻结边界

- 本目录不把合成数据称为实测数据。
- 不把事后 n=20 重放称为预注册或完全独立复现。
- 不把解析旋翼模型、平面均匀等离子体传递模型和其他 FDTD/PO 子模型称为端到端全波验证。
- 未经作者确认，不补写作者身份、单位、基金或通信信息。

