"""Build the bounded stage-one report from verified data; keep v6 unchanged."""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from verify_robustness_stage1 import verify

LABELS = {"fixed_raw": "固定原始七维", "fixed_shape": "固定去幅度五维",
          "fixed_rms": "固定逐样本RMS归一化", "fixed_augmented": "固定衰减增强",
          "per_condition": "各工况重训参考"}


def main():
    source = ROOT / "data/robustness_stage1/results.json"
    verification = verify(source)
    if verification["failures"]:
        raise RuntimeError(verification["failures"])
    d = json.loads(source.read_text(encoding="utf-8"))
    if d["mode"] != "frozen_full":
        raise ValueError("only the full experiment may produce this report")

    def value(arm, metric="accuracy", ci=3):
        v = d["by_arm"][arm][metric][ci]
        return f'{100*v["mean"]:.1f}±{100*v["sample_sd"]:.1f}%'

    def interval(v):
        return f'[{100*v["ci95"][0]:.2f}, {100*v["ci95"][1]:.2f}]'

    p = d["primary"]
    gains = d["paired_contrasts"]["fixed_augmented"]
    clean_delta = gains["accuracy"]["by_condition"][0]
    selected_delta = gains["accuracy"]["by_condition"][3]
    snr = []
    for r in d["runs"]:
        with np.load(ROOT / r["data_file"], allow_pickle=False) as z:
            snr.extend(z["test_sample_snr_db"][3])
    q = np.percentile(snr, [0, 25, 50, 75, 100])
    lines = [
        '# 第一阶段结果：简单尺度处理不足，增强训练有条件地改善识别', '',
        '_2026-08-29；冻结协议后的六次合成实验。数据和程序可审计，尚非实测验证或投稿完成稿。_', '', '---', '',
        '## 📋 完成范围', '',
        '已完成研究问题与四项相邻文献的定向核对、五组配对实验、纯噪声/共同缩放对照、保存模型的独立回放和结果图生成。'
        '旧稿v6、旧实验数值及原物理结论边界保持不变。', '',
        '协议先提交为 `81d70d1`，实验工具先提交为 `c9d1324`，随后才运行正式实验。'
        '新测试种子6000–6005，与旧报告1000–1005不同；因此本报告的重训97.1%与旧报告95.1%不是同一测试集结果，不能混用。', '',
        '## 🔬 核心结果：fp=9.5 GHz', '',
        '该点往返衰减约18.2 dB。每类训练200条、测试50条，六次运行；下列误差为运行间样本SD。', '',
        '| 方案 | 准确率 | 宏平均F1 |', '|---|---:|---:|',
    ]
    for arm in d["config"]["arms"]:
        lines.append(f'| {LABELS[arm]} | {value(arm)} | {value(arm, "macro_f1")} |')
    lines += ['',
        f'增强训练相对原始固定模型的准确率配对差为 **{100*selected_delta["mean"]:.2f}个百分点**，'
        f'描述性95% Student-t区间为{interval(selected_delta)}个百分点。'
        '增强范围是0–20 dB，因此18.2 dB在训练分布支持内，不是未见衰减范围的外推证明。', '',
        '## 📊 完整工况与代价', '',
        '| fp (GHz) | 固定原始 | 固定去幅度 | 固定RMS |', '|---|---:|---:|---:|',
    ]
    for ci, fp in enumerate(d["config"]["fp_ghz"]):
        lines.append(f'| {fp:g} | {value("fixed_raw", ci=ci)} | {value("fixed_shape", ci=ci)} | {value("fixed_rms", ci=ci)} |')
    lines += ['', '| fp (GHz) | 往返衰减(dB) | 固定增强 | 各工况重训 |', '|---|---:|---:|---:|']
    for ci, fp in enumerate(d["config"]["fp_ghz"]):
        lines.append(f'| {fp:g} | {d["attenuation_db"][ci]:.2f} | {value("fixed_augmented", ci=ci)} | {value("per_condition", ci=ci)} |')
    lines += ['',
        f'无层条件下，增强方案准确率由原始固定模型的{value("fixed_raw", ci=0)}变为{value("fixed_augmented", ci=0)}；'
        f'配对差{100*clean_delta["mean"]:.2f}个百分点，区间{interval(clean_delta)}个百分点。'
        '这项代价必须与中等衰减下的改善一起报告。41.5/61.0 dB处增强模型仍接近三分类机会水平；'
        '这些点同时处于增强范围之外且SNR更低，不能把失败唯一归因于训练覆盖。', '',
        '预先指定的主要比较为：六工况等权宏平均F1，RMS减原始固定模型。'
        f'结果为{100*p["mean"]:.2f}个百分点，描述性95%区间{interval(p)}个百分点。'
        '区间跨零，本阶段未建立稳定总体改善；这也不是无效或等价性的证明。'
        '去幅度与增强比较为预先列出的次要分析，不把多工况未校正比较包装为统计发现。', '',
        '![全部工况的准确率与宏平均F1](../paper_figures/robustness_stage1/stage1_performance.png)', '',
        '## 🧪 对照与解释边界', '',
        '| 预处理 | 纯噪声准确率 |', '|---|---:|',
    ]
    for arm in ("fixed_raw", "fixed_shape", "fixed_rms"):
        n = d["controls"]["noise_metrics"][arm]["accuracy"]
        lines.append(f'| {LABELS[arm]} | {100*n["mean"]:.1f}±{100*n["sample_sd"]:.1f}% |')
    lines += ['',
        '纯噪声下，增强和工况重训方案退化为相同的原始纯噪声训练问题，结果相同，不算额外独立验证。'
        '机会水平为33.33%准确率；宏平均F1不能简单套用该数值来判断塌缩成单类的模型。', '',
        '| 整条带噪观测共同缩放，fp=9.5对应倍率 | 准确率 |', '|---|---:|',
    ]
    for arm in ("fixed_raw", "fixed_shape", "fixed_rms", "fixed_augmented"):
        v = d["controls"]["scaled_metrics"][arm]["accuracy"][3]
        lines.append(f'| {LABELS[arm]} | {100*v["mean"]:.1f}±{100*v["sample_sd"]:.1f}% |')
    lines += ['',
        '共同缩放保持每条样本SNR不变；此时五维形状特征与RMS方案保持各自基准性能。'
        '相比之下，固定接收噪声实验中的两者仍大幅退化。'
        '这支持“纯尺度失配可消除，但接收噪声改变后的特征分布仍会造成失效”的模型内解释，'
        '不是对真实等离子体作用的唯一因果分解。', '',
        f'fp=9.5的900条合成测试记录，按已知干净信号功率和固定期望噪声功率计算的实际样本SNR：'
        f'中位数{q[2]:.2f} dB，四分位范围[{q[1]:.2f}, {q[3]:.2f}] dB，'
        f'范围[{q[0]:.2f}, {q[4]:.2f}] dB。它不同于标称参考SNR，且不是实测估计。', '',
        '代表性种子0中，fp=9.5的谱熵均值相对无层训练分布偏移约7.5个训练SD；'
        '该谱熵对整体幅度缩放不敏感，因此RMS归一化不会消除这种噪声相关变化。'
        '这只是特征分布诊断，尚未证明谱熵单独决定模型失效。', '',
        '![fp=9.5的逐类混淆矩阵](../paper_figures/robustness_stage1/stage1_confusion.png)', '',
        '## ✅ 验证与复现', '',
        f'完整软件测试76项通过，旧稿数据一致性检查443项通过。新实验独立回放检查{verification["checks"]}项通过：'
        '由保存的训练特征复算标准化统计、从权重重放预测、从预测重建混淆矩阵/F1/准确率、'
        '重算配对差及区间，并检查样本预算、配置、源码和数据哈希。检查数量不是物理有效性或创新性的证据。', '',
        '图件已生成PNG/SVG/PDF及哈希清单。当前图像查看工具受沙箱限制，备用读取授权也被拒绝；'
        '**人工视觉排版检查尚未完成**，不得将本组图称为投稿定稿。', '',
        '```powershell', 'python -B scripts/run_tests.py',
        'python -B scripts/verify_robustness_stage1.py',
        'python -B scripts/build_robustness_stage1_figures.py',
        'python -B scripts/build_robustness_stage1_report.py', '```', '',
        '正式实验入口为 `python -B scripts/run_robustness_stage1.py`；已有results.json时拒绝覆盖。'
        '重现实验应在隔离目录或另一个检出中运行，保留原始结果；不得删除旧结果后只保留较好的运行。', '',
        '数据：`data/robustness_stage1/results.json`及六个seed NPZ；核验：'
        '`docs/validation/robustness_stage1_verification.json`；图件：`paper_figures/robustness_stage1/manifest.json`。', '',
        '## 📍 后续研究决定', '',
        '在本组合成条件下，第一阶段未支持“只要去掉绝对幅度或做简单归一化就足够”的设想。'
        '增强训练在已有支持范围内有效，但它是常见方法，不能据此宣布已形成新算法贡献。', '',
        '下一阶段优先检验增强收益是否依赖当前生成器、分类器和参数范围：补SVM/RF等简单基线，'
        '采用新种子、转速/尺寸/姿态留出，报告无层性能代价；新的协议须在运行前再冻结。'
        '不得根据本阶段测试逐项试特征后，继续把同一批测试集称为未见数据。', '',
        '等离子体物理场景、频率选择性验证、FDTD局部收敛、合格CST单站数据、实测回波及全文文献审计仍未完成。'
        '论文尚未达到投稿完成状态；本阶段不恢复被撤回的结论。', '',
        '协议和文献边界见[第一阶段协议](研究推进-阶段1协议-2026-08-29.md)。', '',
    ]
    output = ROOT / "docs/研究推进-阶段1结果-2026-08-29.md"
    output.write_text("\n".join(lines), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
