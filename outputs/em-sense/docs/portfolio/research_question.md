# Research question

_EMvision 的问题定义与研究动机，面向导师快速判断项目是否形成清晰科学问题。_

---

## 🎯 为什么研究这个问题

旋翼微多普勒识别通常依赖合成数据或仿真数据训练。当传播信道、回波生成器和目标参数分布同时发生失配时，识别性能的变化不一定能由单个因素的独立增益解释。EMvision 选择等离子体层作为受控信道失配案例，把问题限制在可重复的合成协议内，先回答“训练域怎样匹配”这一方法学问题。

这里的研究对象是**固定测试域上的训练协议表现**，而不是对真实雷达目标进行物理因果归因。

## 🔍 当前难点

### 多个失配因素同时存在

信道、生成器家族和目标参数分布分别改变回波幅度/结构、样本内部表示和运动状态覆盖范围。若只做单因素比较，因素之间的条件作用会被混在一起。

### 加入顺序会改变边际

先匹配哪一个因素会决定后续因素面对的训练背景。固定一条路径得到的增量可能只是路径条件下的差值，不能直接当成因素固有贡献。

### 异常角点可能有多种解释

某个角点性能下降可能来自随机种子、训练实现、特征尺度、类别预测塌缩或真正的协议耦合。仅看均值无法区分这些可能性，需要逐种子和中间量审计。

### 合成证据有明确边界

解析生成器和固定分类器便于控制变量，但不能替代真实介质、全波端到端链路或实测回波。研究问题必须连同适用范围一起定义。

## 🧭 项目试图解决什么

```mermaid
flowchart TB
    accTitle: EMvision question framing
    accDescr: Four research questions connect domain matching combinations, path order, interaction structure, and anomaly auditing on one fixed synthetic test domain.

    fixed_test([📍 Fixed synthetic test domain]) --> q_combo[🎯 Compare C/G/P combinations]
    fixed_test --> q_order[🔍 Audit path order]
    fixed_test --> q_interaction[📊 Estimate conditional interaction]
    fixed_test --> q_anomaly[🧪 Audit seed-dependent anomalies]

    q_combo --> evidence([✅ Protocol-sensitive evidence])
    q_order --> evidence
    q_interaction --> evidence
    q_anomaly --> evidence

    classDef anchor fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#3b0764
    classDef question fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a5f
    classDef result fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    class fixed_test anchor
    class q_combo,q_order,q_interaction,q_anomaly question
    class evidence result
```

具体做法是：

1. 固定测试样本、类别、样本顺序、随机分位数、接收噪声和稀疏散射随机量。
2. 只改变训练端 C/G/P 三个二元因素，得到 `v000`–`v111` 八个角点。
3. 枚举六条因素加入路径，计算路径边际、顺序平均和条件交互。
4. 使用 n=20 配对种子和 50,000 次配对种子块 bootstrap 报告不确定性。
5. 对 v011 保存逐种子预测计数、混淆矩阵、logits 与特征统计，检查是否存在实现性解释。

## 🚫 不在本项目主问题中的内容

- 不把 Shapley 数值解释成物理因果分解或普适重要性排序。
- 不把解析合成数据的高性能解释成真实雷达性能上限。
- 不用已经撤回或不满足单站几何对应关系的 CST 结果支撑主结论。
- 不把 FDTD、PO、HRRP 等辅助支线重新包装成主线端到端验证。

主问题的冻结文字见 [`../paper/manuscript_frozen_final.md`](../paper/manuscript_frozen_final.md)。
