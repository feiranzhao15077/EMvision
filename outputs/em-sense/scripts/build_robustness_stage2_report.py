"""Generate complete CSV and a bounded Chinese summary from verified stage two."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from verify_robustness_stage2 import verify, threadpool_limits

DOMAINS = {"in_distribution": "同分布", "rotation_holdout": "转速留出",
           "length_holdout": "尺寸留出", "aspect_holdout": "姿态留出", "joint_holdout": "联合留出"}
ARMS = {"fixed_raw": "原始", "fixed_shape": "去幅度", "fixed_rms": "RMS", "fixed_augmented": "增强"}


def main():
    path = ROOT / "data/robustness_stage2/results.json"
    with threadpool_limits(limits=1):
        verification = verify(path)
    if verification["failures"]:
        raise RuntimeError(verification["failures"])
    d = json.loads(path.read_text(encoding="utf-8"))
    if d["mode"] != "frozen_full":
        raise ValueError("cannot report smoke data as full results")
    config = d["config"]

    def value(kind, arm, domain, ci=3, metric="accuracy"):
        v = d["by_model"][kind][arm][domain][metric][ci]
        return f'{100*v["mean"]:.1f}±{100*v["sample_sd"]:.1f}%'

    def contrast(v):
        return f'{100*v["mean"]:.2f} [{100*v["ci95"][0]:.2f}, {100*v["ci95"][1]:.2f}]'

    csv_path = ROOT / "data/robustness_stage2/all_conditions.csv"
    rows = []
    for kind in config["models"]:
        for arm in config["arms"]:
            for domain in config["test_domains"]:
                for ci, fp in enumerate(config["fp_ghz"]):
                    row = dict(model=kind, arm=arm, domain=domain, fp_ghz=fp,
                               attenuation_db=d["attenuation_db"][ci])
                    for metric in ("accuracy", "macro_f1"):
                        v = d["by_model"][kind][arm][domain][metric][ci]
                        row.update({metric+"_mean": v["mean"], metric+"_sample_sd": v["sample_sd"],
                                    metric+"_ci95_low": v["ci95"][0], metric+"_ci95_high": v["ci95"][1]})
                    rows.append(row)
    with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = [
        '# 第二阶段结果：跨分类器与参数留出诊断', '',
        '_2026-08-29；三种分类器、四个固定训练方案、五个参数域、六个信道工况、六次运行。全部为合成数据。_', '', '---', '',
        '## 📋 实验范围', '',
        '第一阶段之后冻结了新协议，使用训练10000–10005、测试20000–20005、增强30000–30005的新种子。'
        '每类训练200条、每域测试50条。所有方法使用相同的样本预算，测试阶段不更新模型或训练标准化统计。', '',
        '训练范围为转速60–100 Hz、叶长0.05–0.10 m、俯仰30–70°。'
        '留出范围分别为105–120 Hz、0.105–0.12 m、75–90°；联合留出同时改变三项。'
        '各域共享随机分位数及噪声，所以跨域与跨信道重复不算额外独立样本。', '',
        '## 📊 fp=9.5 GHz的完整方法比较', '',
        '该点衰减约18.2 dB，位于0–20 dB增强训练支持内；但留出域的目标参数未出现在训练范围中。'
        '数据为均值±样本SD的准确率。各模型的全部宏平均F1、区间及其他信道工况见完整CSV/JSON。', '',
    ]
    for kind in config["models"]:
        lines += [f'### {kind.upper()}', '', '| 测试域 | 原始 | 去幅度 | RMS | 增强 |', '|---|---:|---:|---:|---:|']
        for domain in config["test_domains"]:
            vals = ' | '.join(value(kind, arm, domain) for arm in config["arms"])
            lines.append(f'| {DOMAINS[domain]} | {vals} |')
        lines.append('')
    lines += [
        '## 🔬 预定主要比较与无层代价', '',
        '主要比较为MLP增强减原始模型，在四种留出域、前四个信道工况上的宏平均F1差，'
        '每个种子内等权汇总后再计算六次运行统计。单位为百分点，方括号为描述性95% Student-t区间。', '',
        '| 分类器 | 增强−原始的留出域宏平均F1差 | 分析地位 |', '|---|---:|---|',
    ]
    for kind in config["models"]:
        v = d["paired_contrasts"][kind]["fixed_augmented"]["macro_f1"]["heldout_supported"]
        lines.append(f'| {kind.upper()} | {contrast(v)} | {"主要" if kind == "mlp" else "次要"} |')
    lines += ['', 'SVM/RF为预定基线，没有经过超参数搜索；不能把它们的排序视为充分调优后的算法优劣。'
              '主要比较的平均值也不能掩盖个别域的失败。以下为同分布、无层条件的准确率代价：', '',
              '| 分类器 | 原始 | 增强 | 增强−原始及95%区间(pp) |', '|---|---:|---:|---:|']
    for kind in config["models"]:
        v = d["paired_contrasts"][kind]["fixed_augmented"]["accuracy"]["by_domain"]["in_distribution"][0]
        lines.append(f'| {kind.upper()} | {value(kind, "fixed_raw", "in_distribution", 0)} | '
                     f'{value(kind, "fixed_augmented", "in_distribution", 0)} | {contrast(v)} |')
    lines += ['', '## 🧪 噪声与强衰减边界', '',
              '| 分类器纯噪声准确率 | 原始 | 去幅度 | RMS |', '|---|---:|---:|---:|']
    for kind in config["models"]:
        vals = []
        for arm in ("fixed_raw", "fixed_shape", "fixed_rms"):
            v = d["controls"][kind][arm]["accuracy"]
            vals.append(f'{100*v["mean"]:.1f}±{100*v["sample_sd"]:.1f}%')
        lines.append(f'| {kind.upper()} | ' + ' | '.join(vals) + ' |')
    lines += ['', '增强纯噪声与原始纯噪声使用相同训练问题，不重复当作独立证据。'
              '33.33%为均衡三分类机会准确率，不是任意预测分布的宏平均F1。', '',
              '| 增强模型，同分布测试 | 18.2 dB | 41.5 dB | 61.0 dB |', '|---|---:|---:|---:|']
    for kind in config["models"]:
        lines.append(f'| {kind.upper()} | ' + ' | '.join(value(kind, "fixed_augmented", "in_distribution", ci) for ci in (3, 4, 5)) + ' |')
    lines += ['', '41.5/61.0 dB同时超过增强范围且降低SNR，本设计不能唯一分离这两种因素。'
              '未删除任何困难条件；所有360个模型/方案/域/信道组合均保留。', '',
              '## ✅ 复现与验证状态', '',
              f'新实验通过{verification["checks"]}项回放/一致性检查，包括原始数据与本地模型哈希、参数范围、'
              '配对噪声、训练集标准化、逐样本预测、全部指标、配对差与区间。'
              '模型仅从本项目生成且哈希匹配的joblib文件加载；不要把验证脚本用于外部不可信模型。', '',
              'scikit-learn 1.9.0对显式probability=False发出弃用警告；本阶段保持冻结配置，'
              '未启用概率校准，警告不表示训练失败。依赖固定于隔离目录，未修改原有NumPy/SciPy环境。', '',
              '```powershell', 'python -B scripts/run_tests.py',
              'python -B scripts/verify_robustness_stage1.py',
              'python -B scripts/verify_robustness_stage2.py',
              'python -B scripts/build_robustness_stage2_report.py', '```', '',
              '正式运行入口为 `python -B scripts/run_robustness_stage2.py`。输出目录非空时拒绝覆盖；'
              '如需复现，请使用隔离检出或新的 `--output` 相对目录。第一阶段文件未修改。', '',
              '## 📍 本轮判断与剩余工作', '',
              f'在约18.2 dB衰减下，增强MLP同分布准确率为{value("mlp", "fixed_augmented", "in_distribution")}，'
              f'联合留出为{value("mlp", "fixed_augmented", "joint_holdout")}。'
              '增强收益不能消除转速、尺寸和姿态同时变化带来的性能下降。', '',
              f'随机森林联合留出时，原始方案为{value("rf", "fixed_raw", "joint_holdout")}，'
              f'增强方案为{value("rf", "fixed_augmented", "joint_holdout")}；'
              f'配对差及95%区间为{contrast(d["paired_contrasts"]["rf"]["fixed_augmented"]["accuracy"]["by_domain"]["joint_holdout"][3])}个百分点。'
              '该点没有建立增强优于原始方案的证据，不能用跨域平均收益掩盖。', '',
              '第一阶段的单一MLP不足以代表所有分类器；第二阶段的随机森林在相同衰减下原始特征仍保留较多分类能力。'
              '因此应把当前结论收窄为特定训练方案与参数范围的失效诊断，不能声称存在统一的识别崩溃阈值。', '',

              '本阶段是限定生成器下的泛化诊断。六次种子区间不包含物理模型或真实设备不确定性；'
              '尚未完成基于独立实测记录的样本量设计，也没有多重比较的同时覆盖保证。', '',
              '增强训练是已有通用方法，其结果不能自动形成新算法贡献。'
              '应结合各域失效和无层代价判断能否收敛出有价值的问题，不能用一个汇总分数宣布泛化已解决。', '',
              '静态边带平坦性已作补充检查，见[边带检查](研究推进-边带检查-2026-08-29.md)。'
              '等离子体场景来源、完整频率响应回波/动态验证、FDTD局部收敛、CST单站重建、实测数据和完整文献审计仍未完成。'
              '本阶段不恢复原稿撤回的结论，不把数值流水线通过等同于具备投稿条件。', '',
              '完整表格：`data/robustness_stage2/all_conditions.csv`；原始结果、逐样本特征和本地模型位于同目录。'
              '协议见[第二阶段协议](研究推进-阶段2协议-2026-08-29.md)。', '']
    report = ROOT / "docs/研究推进-阶段2结果-2026-08-29.md"
    report.write_text('\n'.join(lines), encoding="utf-8")
    print(report)
    print(csv_path)


if __name__ == "__main__":
    main()
