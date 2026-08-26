# -*- coding: utf-8 -*-
"""证据链程序化核验器（第三轮卓越复核，2026-08-12）。

把 README / 技术报告 / 证据链核对表 / 问答清单中的头条数字与
data/ 缓存、源代码约定逐条自动对账。任何 FAIL 都会导致退出码 1，
可作为 CI 或提交前检查使用。

运行：python tests/verify_claims.py
"""

import json
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
DOCS = os.path.join(ROOT, "docs")
REPORT = os.path.join(DOCS, "技术报告", "技术报告-EMVision.md")
README = os.path.join(ROOT, "README.md")
EVID = os.path.join(DOCS, "证据链核对表.md")
QA = os.path.join(DOCS, "复试答辩问答清单.md")

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))


def doc_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def has(path, needle):
    return needle in doc_text(path)


def load_json(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        return json.load(fh)


def main():
    report = doc_text(REPORT)
    readme = doc_text(README)
    evid = doc_text(EVID)
    qa = doc_text(QA)

    # ---------- 1. 资产计数 ----------
    figs = len([f for f in os.listdir(os.path.join(ROOT, "figures"))
                if f.endswith(".png")])
    demos = len([f for f in os.listdir(os.path.join(ROOT, "scripts"))
                 if f.startswith("demo_") and f.endswith(".py")])
    tests = len([f for f in os.listdir(os.path.join(ROOT, "tests"))
                 if f.startswith("test_") and f.endswith(".py")])
    jsons = len([f for f in os.listdir(DATA) if f.endswith(".json")])
    papers = len([f for f in os.listdir(os.path.join(DATA, "paper_text"))
                  if f.endswith(".txt")])
    q_count = len(re.findall(r"^\d+\.\s", qa, re.M))
    check("计数：49 图", figs == 49, "figures=%d" % figs)
    check("计数：29 脚本", demos == 29, "demos=%d" % demos)
    check("计数：23 测试", tests == 23, "tests=%d" % tests)
    check("计数：19 JSON", jsons == 19, "jsons=%d" % jsons)
    check("计数：36 文献", papers == 36, "papers=%d" % papers)
    check("计数：56 题问答", q_count == 56, "qa=%d" % q_count)
    check("介质圆柱中位误差文档一致（报告 3.1 vs 核对表/README）",
          "3.29 / 1.27 / 3.08" in report
          and "3.29/1.27/3.08" in evid
          and "4.27" in readme and "2.14" in readme and "3.56" in readme)

    # ---------- 2. 陈旧表述清零 ----------
    stale = {
        "README": readme,
        "技术报告": report,
        "证据链": evid,
        "问答": qa,
    }
    stale_needles = [
        # 注：93.3% 为 MLP 基线单次正确值（time_varying_results.json 500 Hz MC 均值 0.950），
        # 已从陈旧清单移除；保留其余旧识别率数字。
        "92.3%", "87.0%", "91.2±2.5", "87.5±2.4", "25 图",
        "50 题", "39 图", "全失效（衰减>40 dB", "同工况对比",
        "NU / 1e9", "空白确认", "首个\"鞘套", "97~100%（透明区）",
        "fp≤8 GHz 97~100%",
    ]
    for doc_name, text in stale.items():
        for needle in stale_needles:
            if needle in text:
                check("陈旧表述清零：%s 不含 %s" % (doc_name, needle),
                      False, "发现残留")
    check("陈旧表述清零（聚合）", True, "")

    # ---------- 3. 头条数字 ↔ 数据缓存对账 ----------
    stats = load_json("recognition_stats.json")
    check("MC 叶片分类 92.7±1.9 出现在报告",
          has(REPORT, "92.7±1.9") and has(README, "92.7±1.9"))
    check("MC 叶片分类 89.2±1.8 出现在报告",
          has(REPORT, "89.2±1.8") and has(README, "89.2±1.8"))
    check("MC 透过鞘套 95.8±0.9 / 52.3±3.3",
          has(REPORT, "95.8±0.9") and has(REPORT, "52.3±3.3"))
    check("MC 融合 76.7±3.3 / 48.6±5.4 / 48.4±3.4",
          has(REPORT, "76.7±3.3") and has(REPORT, "48.6±5.4")
          and has(REPORT, "48.4±3.4"))
    check("配对差 +27.3±6.6 / +0.2±6.0",
          has(README, "+27.3±6.6") and has(README, "+0.2±6.0"))
    check("ci_method 字段在统计缓存",
          "ci_method" in stats and "normal_approx" in stats["ci_method"])

    real = load_json("real_case_71km.json")
    check("71 km 数字：-6.04 / -9.92 / -5.66",
          has(REPORT, "-6.04") and has(REPORT, "-9.92")
          and has(REPORT, "-5.66"))
    check("71 km 分解：4.26 / -0.38",
          has(REPORT, "+4.26") and has(REPORT, "-0.38"))
    check("71 km 缓存字段齐全",
          all(k in real for k in
              ("bare5_db", "pec10_db", "geom_enhance_db",
               "plasma_enhance_db")))

    shell = load_json("drone_plasma_shell.json")
    check("fig34 数字：4.29 / 5.03 / 10.86",
          has(REPORT, "4.29") and has(REPORT, "5.03")
          and has(REPORT, "10.86"))
    check("fig34 缓存字段齐全",
          all(k in shell for k in
              ("bare_db", "opaque_pec_db", "shell_rcs_db")))

    layered = load_json("layered_recognition_stats.json")
    check("fig39 MC：99.3±0.7 / 98.1±1.0",
          has(REPORT, "99.3±0.7") and has(REPORT, "98.1±1.0"))
    check("fig39 MC 缓存 n_runs=6",
          layered.get("n_runs") == 6)

    sens = load_json("layered_sensitivity.json")
    check("敏感性：9.0~16.1 / 3.6~5.9",
          has(REPORT, "9.0~16.1") and has(REPORT, "3.6~5.9"))
    check("敏感性缓存按频率有 min/max（GHz 键）",
          "6.0" in sens.get("atten_db_by_freq_ghz", {})
          and "10.0" in sens.get("atten_db_by_freq_ghz", {}))

    ctrl = load_json("snr_matched_control.json")
    check("匹配对照 MC：平均绝对差 0.012±0.004",
          has(REPORT, "0.012±0.004")
          and abs(ctrl["mean_abs_diff"] - 0.0119) < 0.002
          and ctrl.get("n_runs") == 6
          and len(ctrl.get("pairwise_diff_ci95", [])) == 6)
    check("匹配对照曲线数值（MC 均值）",
          abs(ctrl["acc_sheath"][3] - 0.958) < 0.01
          and abs(ctrl["acc_matched_clean"][3] - 0.953) < 0.01)
    check("匹配对照极端档披露",
          has(REPORT, "3.1±2.4") and has(REPORT, "fp=14"))

    hr = load_json("hr_timevarying_results.json")
    check("fig33：-39.2→-0.9 / 38.3 dB",
          has(REPORT, "-39.2→-0.9") or has(REPORT, "38.3"))
    check("fig33 缓存 PSLR 序列",
          abs(hr["pslr_db"][0] - (-39.19)) < 0.05
          and abs(hr["pslr_db"][-1] - (-0.89)) < 0.05)
    check("fig33 缓存含主瓣指标说明",
          "main_lobe_note" in hr)

    tv = load_json("time_varying_results.json")
    check("时变识别率 MC 范围出现在报告",
          "93.9±1.9" in report and "99.0±0.7" in report)
    accs = tv["accs"]
    check("时变缓存 MC 均值区间 93.9~99.0（n_runs=6）",
          tv.get("n_runs") == 6 and min(accs) >= 0.938
          and max(accs) <= 0.991)

    sweep = np.load(os.path.join(DATA, "sweep_plasma_results.npz"),
                    allow_pickle=True)
    z = sweep["rcs_db"]
    check("扫描最深凹陷 ≈ -28.65 dB",
          abs(float(z.min()) - (-28.65)) < 0.05, "min=%.2f" % z.min())
    check("裸核参考 -9.92",
          abs(float(sweep["bare_db"]) - (-9.92)) < 0.05)

    surf = np.load(os.path.join(DATA, "recognition_surface.npz"))
    acc = surf["acc"]
    fp = surf["fp"]
    atten = surf["atten"]
    fi8 = int(np.argmin(np.abs(fp - 8.0)))
    fi12 = int(np.argmin(np.abs(fp - 12.0)))
    fi14 = int(np.argmin(np.abs(fp - 14.0)))
    check("曲面 fp=8 最低 85.6%（非 97~100）",
          abs(float(acc[fi8].min()) - 0.856) < 0.01,
          "min=%.3f" % acc[fi8].min())
    check("曲面 fp=12 范围 46.7~61.1",
          abs(float(acc[fi12].min()) - 0.467) < 0.01
          and abs(float(acc[fi12].max()) - 0.611) < 0.01)
    check("曲面 fp=14 范围 45.6~55.6",
          abs(float(acc[fi14].min()) - 0.456) < 0.01
          and abs(float(acc[fi14].max()) - 0.556) < 0.01)
    # 失效格平均衰减由缓存实测（2026-08-15 复核：50.8/47.4/56.1，
    # 对应 SNR=5/10/20 dB，n=2/5/2）；旧值 41.0 与缓存不符，已修正。
    fail_means = []
    for s_i in range(acc.shape[2]):
        m = acc[fp >= 12, :, s_i] < 0.5
        fail_means.append(float(atten[fp >= 12, :][m].mean()) if m.sum() else None)
    check("曲面失效区平均衰减（缓存对账）",
          (fail_means[0] is not None and abs(fail_means[0] - 50.7) < 0.1)
          and (fail_means[1] is not None and abs(fail_means[1] - 47.4) < 0.1)
          and (fail_means[2] is not None and abs(fail_means[2] - 56.1) < 0.1),
          "means=%s" % fail_means)
    check("曲面失效区平均衰减写入报告（50.7/47.4/56.1）",
          has(REPORT, "50.7") and has(REPORT, "47.4") and has(REPORT, "56.1"))
    check("曲面 meta 含失效定义",
          os.path.exists(os.path.join(DATA,
                                      "recognition_surface_meta.json")))

    # ---------- 4. 源计算 ↔ 缓存对账（解析快检） ----------
    sys.path.insert(0, ROOT)
    from src.sheath_microdoppler import round_trip_atten_db
    atten_calc = [round_trip_atten_db(10e9, fp * 1e9, 2.4e9, 0.020)
                  for fp in (0.0, 4.0, 8.0, 9.5, 12.0, 14.0)]
    check("解析往返衰减与匹配对照缓存一致",
          all(abs(a - b) < 0.05
              for a, b in zip(atten_calc, ctrl["atten_db"])),
          "calc=%s" % [round(v, 2) for v in atten_calc])

    # ---------- 5. 单位约定静态检查 ----------
    drone_plasma = doc_text(os.path.join(ROOT, "scripts",
                                         "demo_drone_plasma.py"))
    check("fig34 无 NU/1e9 残留", "NU / 1e9" not in drone_plasma)
    check("fig34 FDTD 侧用 2π·NU",
          "plasma_nu=2.0 * np.pi * NU" in drone_plasma)
    test_dp = doc_text(os.path.join(ROOT, "tests",
                                    "test_drone_plasma.py"))
    check("test_drone_plasma 用 2π·2e9",
          "2.0 * np.pi * 2e9" in test_dp)

    # ---------- 7. 3D PO 可行性原型 ----------
    po3d = load_json("po3d_sphere_results.json")
    check("3D PO 缓存含采样与收敛",
          "po_sample" in po3d and "convergence" in po3d
          and len(po3d["po_sample"]["ka"]) == 4)
    check("3D PO 写入报告（4.17）", "4.17" in report and "PO" in report)
    check("3D PO 写入 README", "可行性原型" in readme)

    # ---------- 8. 3D 无人机网格与 PO RCS ----------
    drone3d = load_json("drone3d_rcs.json")
    check("3D 无人机缓存含 RCS 序列",
          "rcs_yaw" in drone3d and "rcs_elev" in drone3d
          and len(drone3d["rcs_yaw"]["deg"]) == 36)
    check("3D 无人机写入报告（4.18）",
          "4.18" in report and "fig42" in report and "fig43" in report)
    check("3D 无人机写入 README", "fig42" in readme and "fig43" in readme)

    # ---------- 9. 3D 等离子体因子与 RCS 识别 ----------
    rec3d = load_json("drone3d_recognition.json")
    accs3d = rec3d.get("accuracy_mean",
                       rec3d.get("accuracy", []))
    check("3D 识别缓存完整且随 fp 退化",
          len(accs3d) == 5 and accs3d[0] > accs3d[-1]
          and rec3d.get("n_runs") == 6
          and len(rec3d.get("accuracy_std", [])) == 5
          and len(rec3d.get("accuracy_ci95", [])) == 5)
    check("3D 识别写入报告（4.19）",
          "4.19" in report and "fig44" in report)
    check("3D 识别写入 README", "fig44" in readme)

    # ---------- 10. 计数与 3D 数字跨文档一致性（第三轮复审） ----------
    plan = doc_text(os.path.join(DOCS, "项目规划与复试准备.md"))
    cur_docs = {"README": readme, "技术报告": report, "证据链": evid,
                "规划": plan, "问答": qa,
                "流程图": doc_text(os.path.join(DOCS, "项目流程图.md"))}
    stale_counts = ["40 图", "41 图", "43 图", "41 张成果图",
                    "43 张成果图", "20 个测试全绿", "21 个测试全绿",
                    "20 个单元测试", "21 个单元测试", "23 个 demo",
                    "24 个 demo", "25 个 demo", "53 题", "11 个缓存",
                    "40 张成果图", "23 个脚本", "共 20 个", "27 篇",
                    "44 图", "44 张成果图", "14 缓存", "14 个缓存",
                    "18 个测试", "54 题", "全失效（衰减>40 dB",
                    "22 个测试全绿", "22 测试全绿", "22 个单元测试",
                    "22 个，全绿", "四轮审稿闭环", "五轮审稿闭环",
                    "45 图", "45 张成果图", "15 缓存", "15 个缓存",
                    "15 个 JSON", "15 个数据缓存", "15 JSON",
                    "46 图", "46 张成果图", "46 图清单", "16 JSON",
                    "16 个 JSON 缓存", "16 个数据缓存", "16 缓存",
                    "16 个 JSON", "47 图", "47 张成果图", "47 图清单",
                    "17 JSON", "17 个 JSON 缓存", "17 个数据缓存",
                    "27 个 demo", "27 demo", "27 脚本", "27 个脚本",
                    "48 图", "48 张成果图", "48 图清单", "18 JSON",
                    "18 个 JSON 缓存", "18 个数据缓存",
                    "28 个 demo", "28 demo", "28 脚本", "28 个脚本",
                    "22 测试", "22 个测试", "22 个测试文件", "22 测试文件",
                    "全部 22 个\n测试文件", "全部 22 个"]
    for name, txt in cur_docs.items():
        for needle in stale_counts:
            if needle in txt:
                check("无陈旧计数：%s 不含 %s" % (name, needle),
                      False, needle)
    check("陈旧计数清零（聚合）", True, "")
    check("23 测试口径（可运行项全绿）",
          "23 个测试文件" in readme and "23 个测试文件" in report
          and "可运行项全绿" in readme)
    check("49 图计数出现在 README/技术报告",
          "49 图" in readme or "49 张成果图" in readme)
    ppt_build = doc_text(os.path.join(ROOT, "output", "build_ppt.py"))
    check("build_ppt 无旧计数",
          all(x not in ppt_build for x in
              ("18 个测试", "40 张成果图", "11 个 JSON", "11 个缓存",
               "53 题", "两轮审稿", "46 张成果图", "16 个 JSON 缓存",
               "22 测试文件", "13 页")))

    # ---------- 11. 项目流程图 ----------
    check("流程图文档存在",
          os.path.exists(os.path.join(DOCS, "项目流程图.md")))
    check("README 嵌入流程图", "项目流程图" in readme and "mermaid" in readme)
    check("技术报告嵌入流程图",
          "项目全链路见图 1" in report or "全链路流程图" in report)

    # ---------- 12. 噪声模型稳健性（起伏模型对比） ----------
    fluct = load_json("drone3d_fluctuation.json")
    check("起伏模型缓存含 3 模型",
          set(fluct.get("models", {})) == {"fixed", "chi2", "lognormal"}
          and len(fluct["models"]["chi2"]["accuracy_mean"]) == 5)
    check("fig45 写入 README/报告",
          "fig45" in readme and "fig45" in report)
    check("3D 数字分布：识别率与 RCS",
          all(x in report for x in ("99.4±0.6", "63.9±2.4", "37.6±4.6",
                                    "-44.2~-10.7", "-27.5~-10.7")))
    check("平板锚点与 |T|^4 写入报告",
          "4πA²/λ²" in report and "|T(f)|⁴" in report)

    # ---------- 13. 3D 噪声地板电平敏感性（第六轮 R1-M1 补齐） ----------
    sens = load_json("drone3d_floor_sensitivity.json")
    floors = sens.get("floors", [])
    acc40 = sens.get("accuracy", {}).get(str(-40.0), {}).get(
        "accuracy_mean", [])
    main3d = load_json("drone3d_recognition.json")
    diff_pp = [100.0 * abs(a - b) for a, b in
               zip(acc40, main3d.get("accuracy_mean", []))]
    check("地板敏感性缓存含五档且 -40 列复现主缓存",
          sorted(floors) == [-50.0, -45.0, -40.0, -35.0, -30.0]
          and len(acc40) == 5
          and len(diff_pp) == 5 and max(diff_pp) <= 0.1,
          "diff_pp=%s" % diff_pp)
    check("fig46 与敏感性结果写入 README/报告",
          "fig46" in readme and "fig46" in report
          and "0.00 pp" in report
          and "61.4%~32.1%" in report)

    # ---------- 14. openEMS 独立求解器交叉验证（fig47） ----------
    oems = load_json("openems_crosscheck.json").get("presets", {})
    meds = {k: oems[k]["median_abs_db"]
            for k in ("tutorial_r20", "benchmark_r20", "benchmark_r25",
                      "benchmark_r30") if k in oems}
    check("openEMS 交叉验证缓存齐（4 组）",
          len(meds) == 4, "keys=%s" % sorted(oems))
    check("openEMS 教程档 PASS（中位<0.5 dB）",
          meds.get("tutorial_r20", 9.0) < 0.5,
          "med=%.3f" % meds.get("tutorial_r20", -1))
    check("openEMS 高频档网格收敛且 λ/30 PASS",
          meds.get("benchmark_r20", 9.0) > meds.get("benchmark_r25", -1)
          > meds.get("benchmark_r30", -1) >= 0
          and meds.get("benchmark_r30", 9.0) < 0.5,
          "meds=%s" % meds)
    check("fig47 写入 README/报告",
          "fig47" in readme and "fig47" in report)

    # ---------- 15. openEMS Drude 共形壳球（fig48） ----------
    plas = load_json("openems_plasma_shell.json")
    rcs = plas.get("shell_rcs_db", {})
    check("共形壳缓存含 5 个 fp",
          set(rcs) == {"0.0", "4.0", "6.0", "9.5", "12.0"},
          "keys=%s" % sorted(rcs))
    nonmono = (rcs["4.0"] < rcs["0.0"] and rcs["6.0"] < rcs["0.0"]
               and rcs["9.5"] > rcs["4.0"] and rcs["12.0"] > rcs["6.0"])
    check("共形壳 RCS 非单调（吸收谷后回升）", nonmono,
          "rcs=%s" % rcs)
    check("fig48 写入 README/报告且含 tsf 口径",
          "fig48" in readme and "fig48" in report
          and "TimeStepFactor=0.2" in report)

    # ---------- 16. openEMS 四旋翼共形壳（fig49） ----------
    drone = load_json("openems_drone_shell.json")
    drcs = drone.get("shell_rcs_db", {})
    check("四旋翼缓存含 4 个 fp",
          set(drcs) == {"0.0", "6.0", "9.5", "12.0"},
          "keys=%s" % sorted(drcs))
    dmono = (drcs["6.0"] < drcs["0.0"] < drcs["9.5"] < drcs["12.0"])
    check("四旋翼 RCS 非单调（吸收谷后回升）", dmono, "rcs=%s" % drcs)
    check("fig49 写入 README/报告",
          "fig49" in readme and "fig49" in report)

    # ---------- 17. 涂层球 Mie 解析解 vs openEMS（基准 2 升级） ----------
    plas2 = load_json("openems_plasma_shell.json")
    ana = plas2.get("analytic_rcs_db", {})
    bias = plas2.get("mesh_bias_db", {})
    check("解析涂层球 Mie 已入缓存（5 点）",
          set(ana) == {"0.0", "4.0", "6.0", "9.5", "12.0"},
          "keys=%s" % sorted(ana))
    biases = [abs(bias[k]) for k in bias]
    check("openEMS vs 解析中位偏差 < 1.5 dB",
          len(biases) == 5 and np.median(biases) < 1.5,
          "median=%.3f %s" % (np.median(biases) if biases else -1, biases))
    check("解析与 openEMS 趋势一致（fp=4/6 谷，fp=9.5/12 回升）",
          ana["4.0"] < ana["0.0"] and ana["6.0"] < ana["0.0"]
          and ana["9.5"] > ana["6.0"] and ana["12.0"] > ana["9.5"])

    # ---------- 18. CST Studio Suite 独立全波交叉验证（4.21） ----------
    cst_json = os.path.join(DOCS, "validation", "cst_po_crosscheck.json")
    check("CST 交叉验证缓存存在",
          os.path.exists(cst_json))
    if os.path.exists(cst_json):
        with open(cst_json, encoding="utf-8") as fh:
            cst_cross = json.load(fh)
        spec = cst_cross.get("stats", {}).get("specular_abs_diff_db", [99.0])
        stats_cst = cst_cross.get("stats", {})
        old = cst_cross.get("old_po_from_checkpoint", {})
        check("CST 镜面方向 PO 吻合 ≤1.5 dB",
              bool(spec) and max(spec) <= 1.5, "spec=%s" % spec)
        check("CST 重算 PO 与检查点可复现",
              abs(stats_cst.get("mean_abs_diff_db", 99.0) - old.get(
                  "mean_abs_diff_db", 0.0)) < 0.05
              and abs(stats_cst.get("max_abs_diff_db", 99.0) - old.get(
                  "max_abs_diff_db", 0.0)) < 0.1,
              "new_mean=%.4f old_mean=%.4f"
              % (stats_cst.get("mean_abs_diff_db", -1.0),
                 old.get("mean_abs_diff_db", -1.0)))
        check("CST 统计写入报告（10.9 dB / ≤1 dB）",
              "10.9" in report and "≤1 dB" in report)
    check("CST 写入报告（4.21）", "4.21" in report and "CST" in report)
    check("CST 写入 README", "CST" in readme and "MLFMM" in readme)

    # ---------- 19. CST 多频点交叉验证（4.21 扩展） ----------
    mf_json = os.path.join(DOCS, "validation", "cst_multi_freq_crosscheck.json")
    check("CST 多频点交叉验证缓存存在",
          os.path.exists(mf_json))
    if os.path.exists(mf_json):
        with open(mf_json, encoding="utf-8") as fh:
            mf = json.load(fh)
        cst_mf = mf.get("cst", {})
        ratios = []
        for f in ("6.0", "8.0", "10.01", "12.0", "14.0"):
            ent = cst_mf.get(f, {})
            if ent.get("total_rcs_integrated_mm2"):
                ratios.append(ent["total_rcs_integrated_mm2"] /
                              ent["official_total_rcs_mm2"])
        check("CST 多频点 Total RCS 对账（0.85~1.15）",
              len(ratios) == 5 and all(0.85 <= r <= 1.15 for r in ratios),
              "ratios=%s" % [round(r, 3) for r in ratios])
        spec10 = [x for c in mf.get("comparison", [])
                  if abs(c["freq_ghz"] - 10.01) < 1e-9
                  for x in c.get("specular_abs_diff_db", [99])]
        check("CST 10.01 GHz 镜面 PO 吻合 ≤1.5 dB",
              bool(spec10) and max(spec10) <= 1.5, "spec10=%s" % spec10)
    check("CST 多频点写入报告（4.21）",
          "多频点" in report and "6/8/10.01/12/14" in report)
    check("CST 多频点写入 README",
          "多频点" in readme and "cst_multi_freq_crosscheck" in readme)

    # ---------- 20. 第 2 步：双极化 + 俯仰 ----------
    s2_json = os.path.join(DOCS, "validation", "cst_stage2_crosscheck.json")
    check("CST 第 2 步（Eφ/俯仰）缓存存在", os.path.exists(s2_json))
    if os.path.exists(s2_json):
        with open(s2_json, encoding="utf-8") as fh:
            s2 = json.load(fh)
        ephi10 = [c for c in s2.get("cases", [])
                  if c.get("polarization") == "Ephi"
                  and abs(c["freq_ghz"] - 10.01) < 1e-9]
        th60 = [c for c in s2.get("cases", [])
                if c.get("polarization") == "th60"]
        if ephi10:
            check("Eφ 10.01 GHz 存在 ≤1 dB 镜面方位",
                  min(ephi10[0]["specular_abs_diff_db"]) <= 1.0,
                  "spec=%s" % ephi10[0]["specular_abs_diff_db"])
        check("俯仰 60° PO 全面失效（平均差 >15 dB）",
              bool(th60) and all(c["mean_abs_diff_db"] > 15 for c in th60),
              "means=%s" % [round(c["mean_abs_diff_db"], 1) for c in th60])
    check("第 2 步写入报告/README",
          "双极化" in report and "俯仰" in report
          and "Eφ" in readme and "俯仰" in readme)

    # ---------- 21. 第 3 步：CST 全波 RCS 序列接入识别 ----------
    s3_json = os.path.join(DOCS, "validation", "cst_3d_recognition.json")
    check("CST 第 3 步（识别外验）缓存存在", os.path.exists(s3_json))
    if os.path.exists(s3_json):
        with open(s3_json, encoding="utf-8") as fh:
            s3 = json.load(fh)
        ctl = s3.get("control_vs_published", {})
        check("第 3 步对照组复现官方头条（≤0.01 pp）",
              ctl.get("max_abs_diff_pp") is not None
              and ctl["max_abs_diff_pp"] <= 0.01,
              "diff=%s" % ctl.get("max_abs_diff_pp"))
        cacc = s3.get("cst_quad", {}).get("accuracy_mean", [])
        check("第 3 步 CST 全波退化趋势稳健",
              len(cacc) == 5 and cacc[0] == 1.0 and cacc[1] == 1.0
              and cacc[3] < cacc[2] and cacc[4] < cacc[3],
              "cacc=%s" % cacc)
    check("第 3 步写入报告/README",
          "全波 RCS 序列接入" in report
          and "四旋翼类" in report
          and "CST 全波" in readme and "96.7" in readme)

    # ---------- 6. 汇总 ----------
    fails = [c for c in CHECKS if not c[1]]
    print("证据链核验：%d 项通过，%d 项失败" % (len(CHECKS) - len(fails),
                                          len(fails)))
    for name, ok, detail in CHECKS:
        print("%s %s%s" % ("PASS" if ok else "FAIL", name,
                           ("  [%s]" % detail) if detail else ""))
    if fails:
        return 1
    print("全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
