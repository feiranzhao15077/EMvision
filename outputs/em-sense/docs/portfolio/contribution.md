# Contribution

_面向导师沟通的个人科研工作概括；正式陈述前应按本人实际参与范围核对。_

---

## 📋 Contribution map

| Work area | Work completed in EMvision | Evidence entry |
| --- | --- | --- |
| 理论建模 | 建立 Drude 等离子体传递、双程基带观测和旋翼叶片积分回波的解析链路；明确模型假设和适用边界 | [`manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md) 1.1–1.3 |
| 仿真设计 | 将信道、生成器家族、参数分布组织为严格配对的 C/G/P `2×2×2` 训练域干预；固定测试域并保存 n=20 种子协议 | [`results.json`](../../data/factorial_attribution_n20/results.json)；[`factorial_attribution_n20_verification.json`](../validation/factorial_attribution_n20_verification.json) |
| 数据处理 | 实现七维特征提取、训练集标准化、标签/噪声/随机量配对，以及 v011 逐种子预测和特征审计 | [`v011_n20_logits_features.md`](../validation/v011_n20_logits_features.md) |
| 实验分析 | 计算八角点 Macro-F1、六条路径边际、Shapley 顺序平均、条件二阶交互和 CGP 三阶交互 | [`manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md) 3.1–3.4 |
| 统计验证 | 使用 50,000 次配对种子块 bootstrap；保留负对照、异常种子和不确定性区间，不把结果包装成单一确定性结论 | [`factorial_attribution_n20_verification.json`](../validation/factorial_attribution_n20_verification.json) |
| 代码实现 | 维护解析生成、识别、图件生成、验证脚本和测试入口；工程测试记录保留通过/失败状态 | [`README.md`](../../README.md)；[`test_results.json`](../validation/test_results.json) |
| 文档整理 | 维护论文冻结稿、证据链、验证清单、图件清单及本导师展示 portfolio | [`manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md)；本目录 |

## 🧪 可向导师说明的工作方式

可以将个人工作概括为一条闭环：

```mermaid
flowchart LR
    accTitle: EMvision individual workflow
    accDescr: The researcher connects modeling, paired experiment design, data processing, statistical analysis, and evidence documentation into one reproducible workflow.

    modeling[⚙️ 理论建模] --> design[🧪 仿真设计]
    design --> processing[📊 数据处理]
    processing --> analysis[🔍 实验分析]
    analysis --> documentation[📝 证据整理]

    classDef work fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a5f
    classDef evidence fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    class modeling,design,processing,analysis work
    class documentation evidence
```

这段表述突出**可复核的科研训练能力**：把物理假设转成可执行协议，把输出转成统计量，再把统计量与文件证据对应起来。它不等同于声称完成了真实场景实验或独立全波验证。

## ⚠️ 使用边界

若某一模块并非本人独立完成，向导师介绍时应改为“参与”“协助”或明确合作分工。尤其不要把仓库中保留的历史支线、第三方参考代码或模板资源直接表述为个人原创成果。
