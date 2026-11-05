# Methodology

_EMvision 的模型链、实验协议和验证层次；只描述已完成的数值流程。_

---

## 🔗 Model chain

```mermaid
flowchart LR
    accTitle: EMvision model chain
    accDescr: Inputs define the synthetic conditions, physical models generate rotor echoes, seven-dimensional features feed an MLP, and paired factorial audits quantify protocol sensitivity.

    input([📥 Input conditions]) --> physics[⚙️ Physical modeling]
    physics --> signal[🔊 Signal generation]
    signal --> data_analysis[📊 Data analysis]
    data_analysis --> validation([✅ Validation])

    classDef start fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#3b0764
    classDef process fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a5f
    classDef analysis fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#713f12
    classDef success fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    class input start
    class physics,signal process
    class data_analysis analysis
    class validation success
```

## 📥 Input

| Input family | Frozen setting |
| --- | --- |
| Carrier and plasma | `f0=10 GHz`, `fp=9.5 GHz`, `fν=2.4 GHz`, layer thickness `0.020 m` |
| Rotor classes | 2、3、4 叶旋翼 |
| Source parameter domain | 转速 60–100 Hz、叶长 0.05–0.10 m、俯仰角 30–70° |
| Joint holdout domain | 转速 105–120 Hz、叶长 0.105–0.120 m、俯仰角 75–90° |
| Sampling | 200 kHz，观测时长 0.05 s |
| Replication | 外层种子 0–19，共 20 个 |

## ⚙️ Physical modeling

1. 用 Drude 介电函数描述等离子体层的受控传播条件。
2. 通过复幅度传递系数构造双程静态基带观测 `y(t)=a s(t)+n(t)`。
3. 旋翼回波由叶片积分模型生成；连续叶片和稀疏点散射生成器分别承担不同的生成器家族水平。
4. 这些模型用于合成条件与协议审计，未被解释为经过实测标定的真实信道或探测距离模型。

## 🔊 Signal generation

- 对每个样本生成带接收噪声的复基带旋翼回波。
- 提取包络闪烁频率、正频侧谱宽、包络均值、包络标准差、峰度、谱熵和直流能量占比七维特征。
- 标准化参数只由训练集计算，避免使用测试域统计量。

## 📊 Data analysis

### C/G/P full-factorial intervention

| Factor | 0 level | 1 level |
| --- | --- | --- |
| `C` | 源信道 | 匹配测试端信道 |
| `G` | 连续叶片生成器 | 稀疏点散射生成器 |
| `P` | 源参数范围 | 联合外推参数范围 |

所有角点共享配对的类别、样本顺序、随机分位数、接收噪声和稀疏散射随机量；只改变训练库中的冻结因素水平。主分类器是单隐层 32 单元 MLP，主指标为 Macro-F1。

### Path and interaction audit

- 八个角点：`v000`–`v111`。
- 六条路径：`C→G→P`、`C→P→G`、`G→C→P`、`G→P→C`、`P→C→G`、`P→G→C`。
- 路径边际：相邻角点 Macro-F1 差值。
- Shapley：六条路径边际的顺序平均摘要，不解释为物理因果归因。
- 条件交互：`CG|P`、`CP|G`、`GP|C`；三阶交互为 `CGP` 八角点交替差分。

## ✅ Validation

| Validation layer | What it checks | Evidence |
| --- | --- | --- |
| Paired n=20 | 主角点、路径和交互结果的种子波动 | [`factorial_attribution_n20_verification.json`](../validation/factorial_attribution_n20_verification.json) |
| Bootstrap | 50,000 次配对种子块 percentile CI | [`results.json`](../../data/factorial_attribution_n20/results.json) |
| Negative controls | 纯噪声与标签置乱是否接近三分类机会水平 | [`protocol_controls.json`](../../data/protocol_controls.json) |
| Robustness diagnostics | 分类器、生成器、特征族和信道算子条件性 | [`图7_稳健性诊断_中文修正版.png`](../figures/undergrad_sample/图7_稳健性诊断_中文修正版.png) |
| v011 audit | 逐种子预测、logits、特征分布和标准化检查 | [`v011_n20_logits_features.md`](../validation/v011_n20_logits_features.md) |
| Engineering tests | 代码和数值单元测试记录 | [`test_results.json`](../validation/test_results.json) |

## 📌 Interpretation rule

最终结论属于“解析生成器—七维表示—MLP—固定合成测试域”条件下的协议敏感性。模型、表示、信道和数据分布任一改变，都需要重新验证，不能仅凭当前角点结果外推到真实雷达系统。
