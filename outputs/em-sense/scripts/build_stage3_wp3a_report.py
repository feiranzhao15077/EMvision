"""Build the complete WP3A CSV and bounded Chinese result report."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from verify_stage3_wp3a import verify


def main():
    result_path = ROOT / "data/simulation_only_stage3_wp3a/results.json"
    verification = verify(result_path)
    if verification["failures"]:
        raise RuntimeError(verification["failures"])
    data = json.loads(result_path.read_text(encoding="utf-8"))
    if data["mode"] != "frozen_full":
        raise ValueError("cannot report smoke data as formal WP3A results")
    acceptance = data["protocol"]["acceptance"]
    flat = []
    for row in data["rows"]:
        for f in row["frequencies"]:
            out = {
                "model": row["model"], "cells_per_lambda": row["cells_per_lambda"],
                "time_factor": row["time_factor"],
                "contour_margin_lambda": row["contour_margin_lambda"],
                "frequency_hz": f["frequency_hz"],
                "median_absolute_error_db": f["median_absolute_error_db"],
                "p90_absolute_error_db": f["p90_absolute_error_db"],
                "backscatter_absolute_error_db": f["backscatter_absolute_error_db"],
                "fdtd_backscatter_dbm": f["fdtd_backscatter_dbm"],
                "reference_backscatter_dbm": f["reference_backscatter_dbm"],
                "normalized_contour_residual": row["solver_info"]["normalized_contour_residual"],
                "elapsed_seconds": row["elapsed_seconds"],
            }
            out["passes_median"] = out["median_absolute_error_db"] <= acceptance["median_absolute_error_db"]
            out["passes_p90"] = out["p90_absolute_error_db"] <= acceptance["p90_absolute_error_db"]
            out["passes_backscatter"] = out["backscatter_absolute_error_db"] <= acceptance["backscatter_absolute_error_db"]
            out["passes_joint"] = out["passes_median"] and out["passes_p90"] and out["passes_backscatter"]
            flat.append(out)
    csv_path = result_path.parent / "all_frequency_rows.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)

    summaries, adjacent = {}, {}
    for model in data["protocol"]["models"]:
        rows = [r for r in flat if r["model"] == model]
        summaries[model] = {
            "median_pass": sum(r["passes_median"] for r in rows),
            "p90_pass": sum(r["passes_p90"] for r in rows),
            "back_pass": sum(r["passes_backscatter"] for r in rows),
            "joint_pass": sum(r["passes_joint"] for r in rows),
            "median_range": [min(r["median_absolute_error_db"] for r in rows), max(r["median_absolute_error_db"] for r in rows)],
            "p90_range": [min(r["p90_absolute_error_db"] for r in rows), max(r["p90_absolute_error_db"] for r in rows)],
            "back_range": [min(r["backscatter_absolute_error_db"] for r in rows), max(r["backscatter_absolute_error_db"] for r in rows)],
            "residual_range": [min(r["normalized_contour_residual"] for r in rows), max(r["normalized_contour_residual"] for r in rows)],
        }
        lookup = {(r["cells_per_lambda"], r["time_factor"], r["contour_margin_lambda"], r["frequency_hz"]): r for r in rows}
        comparisons = []
        mc = data["protocol"]["models"][model]
        for t in data["protocol"]["grid"]["time_factors"]:
            for m in data["protocol"]["grid"]["contour_margin_lambda"]:
                for f in mc["frequencies_hz"]:
                    for c0, c1 in zip(data["protocol"]["grid"]["cells_per_lambda"][:-1],
                                      data["protocol"]["grid"]["cells_per_lambda"][1:]):
                        v0 = lookup[c0, t, m, f]["fdtd_backscatter_dbm"]
                        v1 = lookup[c1, t, m, f]["fdtd_backscatter_dbm"]
                        comparisons.append(abs(v1 - v0))
        adjacent[model] = {
            "passed": sum(v <= acceptance["adjacent_grid_backscatter_change_db"] for v in comparisons),
            "range": [min(comparisons), max(comparisons)],
        }

    def rng(v):
        return f"{v[0]:.2f}–{v[1]:.2f}"

    lines = [
        "# 第三阶段WP3A结果：二维FDTD解析锚点与离散敏感性", "",
        "_2026-08-29；32项求解、96条频率结果。预定验收线未整体通过。_", "", "---", "",
        "## 📋 计算范围", "",
        "按照结果生成前冻结的协议，PEC圆柱使用2/3/4 GHz，均匀Drude等离子体圆柱使用4/6/8 GHz。每个模型运行20/30/45/60 cells/λ、3.0/4.5倍时间窗及0.5/0.75λ NFFF轮廓的全部组合。所有32项求解和96条频率结果均保留，没有依据误差大小删除工况。", "",
        "Mie参考使用请求的0.10 m物理半径，所以误差包含阶梯几何误差。归一化轮廓残余是末时刻轮廓场相对入射峰值的数值诊断，不是严格的频域误差界，也不能单独证明远场结果收敛。", "",
        "## 📊 预定验收结果", "",
        "| 模型 | 中位误差≤1 dB | P90≤3 dB | 背向≤2 dB | 三项联合通过 | 相邻网格背向变化≤1 dB |",
        "|---|---:|---:|---:|---:|---:|",
        f'| PEC | {summaries["pec"]["median_pass"]}/48 | {summaries["pec"]["p90_pass"]}/48 | {summaries["pec"]["back_pass"]}/48 | {summaries["pec"]["joint_pass"]}/48 | {adjacent["pec"]["passed"]}/36 |',
        f'| Drude | {summaries["drude"]["median_pass"]}/48 | {summaries["drude"]["p90_pass"]}/48 | {summaries["drude"]["back_pass"]}/48 | {summaries["drude"]["joint_pass"]}/48 | {adjacent["drude"]["passed"]}/36 |',
        "",
        "| 模型 | 中位绝对误差范围(dB) | P90范围(dB) | 背向误差范围(dB) | 归一化末时刻轮廓残余 | 相邻网格背向变化范围(dB) |",
        "|---|---:|---:|---:|---:|---:|",
        f'| PEC | {rng(summaries["pec"]["median_range"])} | {rng(summaries["pec"]["p90_range"])} | {rng(summaries["pec"]["back_range"])} | {summaries["pec"]["residual_range"][0]:.4f}–{summaries["pec"]["residual_range"][1]:.4f} | {rng(adjacent["pec"]["range"])} |',
        f'| Drude | {rng(summaries["drude"]["median_range"])} | {rng(summaries["drude"]["p90_range"])} | {rng(summaries["drude"]["back_range"])} | {summaries["drude"]["residual_range"][0]:.4f}–{summaries["drude"]["residual_range"][1]:.4f} | {rng(adjacent["drude"]["range"])} |',
        "",
        "PEC的全角总体误差在部分设置下较小，但低频背向和相邻网格变化没有稳定通过。Drude背向误差最高7.22 dB，相邻网格变化只有6/36通过，最大变化7.51 dB。提高cells/λ没有形成可据以外推的单调收敛序列。", "",
        "## 🔬 判断与处理", "",
        "WP3A的程序完整性通过，但科学验收失败。当前二维FDTD/NFFF链路不能支持深零点或约1 dB以内材料效应的精确归因。不能因为中位误差较小而忽略背向观测量的失败，也不能把末时刻残余较小当作背向RCS已收敛。", "",
        "因此暂缓WP3B包覆壳层效应量扫描。下一步先诊断NFFF轮廓不变性、时间DFT窗和圆柱阶梯边界；修复必须先在PEC和均匀Drude解析锚点上通过预定条件，再恢复壳层研究。不得为通过而删除2 GHz PEC或8 GHz Drude等困难频点。", "",
        "本结果不会恢复旧稿的−0.38 dB净效应或深零点精度结论。它反而给出了继续撤回这些数字的直接数值依据。", "",
        "## ✅ 可复现与核验", "",
        f'独立核验共{verification["checks"]}项，包含协议、源码和曲线哈希、离散参数、解析曲线重算、96条指标及残余归一化，失败0项。正式矩阵耗时约{data["elapsed_seconds"]/60:.1f}分钟。核验通过只表示存储和计算可回放，不表示验收阈值通过。', "",
        "完整逐频结果见 \`data/simulation_only_stage3_wp3a/all_frequency_rows.csv\`，全角FDTD/Mie曲线见同目录 \`curves.npz\`。冻结协议见 \`docs/validation/simulation_only_stage3_wp3a_protocol.json\`。", "",
    ]
    report = ROOT / "docs/研究推进-阶段3-WP3A结果-2026-08-29.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    print(report)
    print(csv_path)


if __name__ == "__main__":
    main()
