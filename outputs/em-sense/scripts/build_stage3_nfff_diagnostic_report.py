"""Build the bounded report for the post-hoc NFFF diagnosis."""
from __future__ import annotations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from verify_stage3_nfff_diagnostic import verify


def main():
    path = ROOT / "data/simulation_only_stage3_nfff_diagnostic/results.json"
    verification = verify(path)
    if verification["failures"]:
        raise RuntimeError(verification["failures"])
    data = json.loads(path.read_text(encoding="utf-8"))
    decisions = {}
    for case_name, case in data["protocol"]["selected_cases"].items():
        rows = sorted((r for r in data["rows"] if r["case"] == case_name),
                      key=lambda r: r["contour_margin_lambda"])
        selected = []
        for row in rows:
            selected.append(next(
                f for f in row["frequencies"]
                if f["frequency_hz"] == case["primary_frequency_hz"]))
        legacy_delta = abs(selected[1]["legacy"]["fdtd_backscatter_dbm"]
                           - selected[0]["legacy"]["fdtd_backscatter_dbm"])
        corrected_delta = abs(
            selected[1]["empty_subtracted"]["fdtd_backscatter_dbm"]
            - selected[0]["empty_subtracted"]["fdtd_backscatter_dbm"])
        reduction = 1.0 - corrected_delta / legacy_delta
        line = data["protocol"]["diagnostic_success_lines"]
        decisions[case_name] = {
            "rows": rows, "selected": selected,
            "legacy_contour_delta_db": legacy_delta,
            "corrected_contour_delta_db": corrected_delta,
            "reduction_fraction": reduction,
            "passes_reduction": reduction >= line["contour_discrepancy_reduction_fraction"],
            "passes_contour": corrected_delta <= line["maximum_empty_subtracted_contour_discrepancy_db"],
            "passes_mie": all(
                f["empty_subtracted"]["backscatter_absolute_error_db"]
                <= line["maximum_empty_subtracted_mie_backscatter_error_db"]
                for f in selected),
        }
    lines = [
        "# 第三阶段NFFF事后诊断：空域电流扣除", "",
        "_2026-08-29；病例依据WP3A最差轮廓差异选取，只用于故障定位，不是确认性验证。_", "",
        "---", "",
        "## 📋 诊断问题", "",
        "当前NFFF对总场等效电流积分，理论上闭合轮廓上的入射平面波贡献应相消。诊断假设是离散相消不完整造成轮廓依赖。"
        "对每个目标运行完全相同的空域模型，在复数DFT电流层面扣除Jz、Mx和My后重新合成远场。", "",
        "PEC选择45 cells/λ、4.5倍时间窗、2 GHz；Drude选择30 cells/λ、4.5倍时间窗、8 GHz。"
        "二者均比较0.5λ和0.75λ轮廓。选择依据已披露，不能把这四项当成全矩阵独立复验。", "",
        "## 📊 预定诊断线结果", "",
        "| 病例 | 原轮廓差(dB) | 扣除后轮廓差(dB) | 降幅 | 两轮廓扣除后Mie背向误差(dB) | 诊断线结论 |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for case_name in ("pec", "drude"):
        d = decisions[case_name]
        errs = [x["empty_subtracted"]["backscatter_absolute_error_db"]
                for x in d["selected"]]
        label = "PEC" if case_name == "pec" else "Drude"
        passed = d["passes_reduction"] and d["passes_contour"] and d["passes_mie"]
        lines.append(
            f'| {label} | {d["legacy_contour_delta_db"]:.2f} | '
            f'{d["corrected_contour_delta_db"]:.2f} | {100*d["reduction_fraction"]:.1f}% | '
            f'{errs[0]:.2f} / {errs[1]:.2f} | {"全部通过" if passed else "未全部通过"} |')
    lines += [
        "",
        "PEC扣除后轮廓差没有下降，反而由5.11 dB变为5.15 dB。Drude下降约59.6%，但扣除后仍相差5.09 dB；"
        "两个轮廓的Mie背向误差约3.41和1.67 dB，未同时满足≤2 dB。预定诊断线没有完整通过。", "",
        "目标与空域运行的入射DFT逐位一致，差异不是由两次运行的入射归一化随机变化引起。空域自身背向残余在所选Drude病例约−31.9至−30.2 dB·m，"
        "说明总场离散抵消会污染较弱散射；但PEC反例表明它不是轮廓依赖的唯一原因。", "",
        "## 🔬 结论与下一步", "",
        "空域电流扣除可以作为后续求解器选项继续研究，但不能据此宣布NFFF已修复。下一步应检查轮廓离TF/SF边界仅固定5个网格、"
        "等效电流的Yee空间插值及入射/散射场分离方式，并用解析入射场或独立散射场轮廓进行小型因子诊断。", "",
        "WP3B继续暂缓。任何修复都必须重新运行原WP3A全部32项矩阵并通过原冻结阈值，不能只展示这两个事后选中的病例。", "",
        "## ✅ 独立核验", "",
        f'共{verification["checks"]}项检查通过、0项失败，包括源码与存档哈希、目标/空域坐标一致、入射DFT一致、'
        "从保存的复等效电流独立重合成三组远场、Mie参考和全部误差指标。核验通过不改变诊断线失败的结论。", "",
        "机器可读协议见 \`docs/validation/simulation_only_stage3_nfff_diagnostic_protocol.json\`；"
        "结果和复电流见 \`data/simulation_only_stage3_nfff_diagnostic/\`。", "",
    ]
    report = ROOT / "docs/研究推进-阶段3-NFFF事后诊断-2026-08-29.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
