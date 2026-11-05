# EMvision

_面向导师查看的本科科研项目摘要；科学内容以冻结论文和已保存证据为准。_

---

## 📚 Research Background

EMvision 面向低空旋翼目标的电磁感知与微多普勒识别问题。项目使用解析传播模型、旋翼回波生成器和轻量分类器构造可复核的合成研究链，重点观察等离子体衰减场景下训练域与固定测试域之间的失配。

项目的核心出发点不是宣称真实雷达性能，而是把三类训练域差异拆开：

- `C`：信道匹配；
- `G`：生成器家族匹配；
- `P`：目标参数分布匹配。

这些因素同时变化时，单因素或固定加入顺序可能掩盖条件作用，因此项目采用严格配对的全因子协议进行审计。

## 🎯 Scientific Question

当前主线对应四个问题：

1. C/G/P 不同训练域匹配组合如何改变固定测试域性能？
2. 单因素边际是否依赖加入顺序？
3. 三因素之间是否存在明显条件交互和高阶非加性？
4. 观察到的异常和路径效应是否可能由种子波动、异常角点或实现问题解释？

## 🔗 Technical Route

```mermaid
flowchart LR
    accTitle: EMvision research route
    accDescr: The project moves from a fixed synthetic test problem through physical modeling, signal generation, factorial intervention, statistical analysis, and validation audits.

    problem([🎯 Problem]) --> model[⚙️ Model]
    model --> simulation[🧪 Simulation]
    simulation --> analysis[📊 Analysis]
    analysis --> validation([✅ Validation])

    classDef start fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#3b0764
    classDef process fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a5f
    classDef test fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#713f12
    classDef success fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    class problem start
    class model,analysis process
    class simulation test
    class validation success
```

| Stage | Project implementation |
| --- | --- |
| Problem | 固定合成测试域上的旋翼微多普勒三分类与多重域失配 |
| Model | Drude 等离子体传递、旋翼叶片积分回波、七维特征和单隐层 MLP |
| Simulation | `2×2×2` C/G/P 训练域干预，8 个角点、6 条加入路径、20 个外层种子 |
| Analysis | Macro-F1、端点增益、路径边际、Shapley 顺序平均、条件二阶和三阶交互 |
| Validation | 配对种子块 bootstrap、负对照、跨模型/表示诊断和 v011 逐种子审计 |

## ✅ Main Contribution

本项目已经完成、且适合向导师展示的贡献是：

1. 在固定合成旋翼微多普勒测试域上，建立严格配对的 C/G/P `2×2×2` 全因子训练域干预协议。
2. 用 n=20 外层种子量化 8 个角点、6 条加入路径、条件交互和三阶非加性，并用 50,000 次配对种子块 bootstrap 给出区间。
3. 对 v011 异常角点保存逐种子预测计数、混淆矩阵、logits 及标准化前后特征审计，区分种子依赖现象与可推广机制。
4. 将传播模型、旋翼回波、特征提取、分类器、统计分析和证据文件组织为可复核的工程链路。

这里的贡献是**协议化量化与边界清晰的数值证据**，不是新物理机制、普适重要性排序或真实雷达性能上限。

## 📊 Representative Results

| Result | Frozen value | Reading |
| --- | ---: | --- |
| v000 Macro-F1 | 0.1864 | 未匹配基线角点 |
| v111 Macro-F1 | 0.9897 | 三因素均匹配角点 |
| v000 → v111 endpoint gain | 0.8033 `[0.7729, 0.8299]` | 95% bootstrap CI |
| CGP interaction | 0.5925 `[0.5260, 0.6620]` | 三阶交互，95% bootstrap CI |
| v011 collapse | 17/20 seeds | Macro-F1 = 0.1667 的单类塌缩 |
| v011 partial recovery | 3/20 seeds | Macro-F1 = 0.3063–0.3513 |
| Noise-only control | 32.4±2.2% | 接近三分类机会水平 |

详细的结论—证据映射见 [`key_results.md`](key_results.md)，图件槽位见 [`figures/README.md`](figures/README.md)。

## 📌 Current Status

- 论文主科学内容和主统计结果已冻结，当前任务是整理导师展示材料。
- 现有 Word/PDF 论文样稿和模板版可编辑 PPT 用于展示，不代表已经投稿或已经完成真实场景验证。
- 历史版本、支线实验和审计文件保留在仓库中；本目录只提供面向导师的阅读入口。
- n=20 主结果的独立复核记录为 `status: passed`，验证文件报告 2,945 项检查无失败；工程测试记录显示 92 项通过。

## ⚠️ Limitations

当前结论限于解析生成器、静态等离子体工况、七维手工特征、单隐层 MLP、固定联合外推测试域和 20 个外层仿真种子。模型幅度没有按实际雷达方程或绝对接收功率标定；CST 单站逐角数据、频率选择性动态信道、全波到识别的端到端验证和实测回波仍缺失。因此结果只能解释为当前“生成器—表示—分类器”条件下的协议敏感性证据，不能外推为真实雷达性能或普遍物理机制。

完整限制清单见 [`limitations.md`](limitations.md)。
