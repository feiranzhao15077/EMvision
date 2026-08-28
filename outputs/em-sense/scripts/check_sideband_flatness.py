"""Diagnostic response-flatness check; not a dynamic-channel or full-wave run.

For monochromatic illumination, outbound propagation is at f0 and the returned
sideband is at f0+fd, so the diagnostic response is T(f0)*T(f0+fd). The tip
instantaneous Doppler scale is not assumed to be a strict Fourier support bound;
the entire sampled Nyquist interval is checked separately.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.constants import C0
from src.micro_doppler import max_micro_doppler
from src.sheath_microdoppler import slab_transmission, layered_transmission


def calculate():
    config = json.loads((ROOT / "docs/validation/robustness_stage1_protocol.json").read_text())
    fc, nu, thickness = config["carrier_hz"], config["collision_hz"], config["thickness_m"]
    tip = float(max_micro_doppler(120, .12, np.pi/2, fc))
    assert np.isclose(tip, 2*(2*np.pi*120*.12)/(C0/fc))
    bands = {"tip_instantaneous_doppler_scale": tip,
             "sampled_nyquist_interval": config["sample_rate_hz"]/2}
    arrays, rows = {}, []
    for name, bandwidth in bands.items():
        for fp in config["fp_ghz"]:
            center = slab_transmission(fc, fp*1e9, nu, thickness)
            grid_checks = []
            for n in (129, 257, 513):
                offset = np.linspace(-bandwidth, bandwidth, n)
                returned = slab_transmission(fc+offset, fp*1e9, nu, thickness)
                ratio = returned / center
                phase = np.unwrap(np.angle(ratio))
                linear = np.polyval(np.polyfit(offset/bandwidth, phase, 1), offset/bandwidth)
                grid_checks.append(dict(points=n,
                    max_complex_relative_difference=float(np.max(np.abs(ratio-1))),
                    amplitude_span_db=float(np.ptp(20*np.log10(np.abs(ratio)))),
                    max_phase_difference_rad=float(np.max(np.abs(phase))),
                    nonlinear_phase_residual_rad=float(np.max(np.abs(phase-linear)))))
            # Cross-implementation check at the endpoints and carrier only.
            cross = []
            for frequency in (fc-bandwidth, fc, fc+bandwidth):
                airy = slab_transmission(frequency, fp*1e9, nu, thickness)
                tmm = layered_transmission(frequency, np.full(20, fp*1e9), nu, thickness/20)
                cross.append(float(abs(tmm-airy)/abs(airy)))
            if max(cross) > 1e-9 or not np.all(np.isfinite(ratio)):
                raise RuntimeError("cross-implementation response check failed")
            key = name + "__fp_" + str(fp)
            arrays[key+"__offset_hz"] = offset
            arrays[key+"__relative_response"] = ratio
            rows.append(dict(band=name, half_width_hz=bandwidth, fp_ghz=fp,
                             center_roundtrip_attenuation_db=float(-40*np.log10(abs(center))),
                             grid_checks=grid_checks, uniform_tmm_relative_errors=cross))
    return config, bands, rows, arrays


def main():
    output = ROOT / "docs/validation/sideband_flatness"
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("preserve existing sideband check; refusing to overwrite")
    config, bands, rows, arrays = calculate()
    output.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output/"responses.npz", **arrays)
    sources = [Path(__file__), ROOT/"src/constants.py", ROOT/"src/micro_doppler.py",
               ROOT/"src/sheath_microdoppler.py", ROOT/"src/fdtd_plasma.py",
               ROOT/"docs/validation/robustness_stage1_protocol.json"]
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    data = dict(status="complete", model="stationary uniform slab; H(fd)=T(f0)*T(f0+fd)",
                carrier_hz=config["carrier_hz"], collision_hz=config["collision_hz"], thickness_m=config["thickness_m"],
                bands=bands, rows=rows, numpy=np.__version__,
                source_sha256={str(p.relative_to(ROOT)).replace("\\", "/"):sha(p) for p in sources},
                responses_sha256=sha(output/"responses.npz"),
                limitations="Grid-sampled analytic transfer-function check only. Not a strict continuous-frequency bound, not real plasma validation, not a time-varying channel simulation. Tip Doppler scale is not strict Fourier support.")
    (output/"results.json").write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
    lines = ['# 当前参数下的边带传递函数平坦性检查', '',
             '_2026-08-29；静止、均匀、外置20 mm平板的解析诊断。未运行CST/FDTD或动态信道。_', '',
             '## 🔬 检查定义', '',
             '单频照射先以f₀穿越介质，目标运动产生返回边带f₀+fD，因此此处采用H(fD)=T(f₀)T(f₀+fD)，'
             '比较H(fD)/H(0)=T(f₀+fD)/T(f₀)。不能把单频发射的两次传播都自动改成边带频率。', '',
             f'采用项目最大转速120 Hz、叶长0.12 m、俯仰90°，叶尖瞬时多普勒尺度为±{bands["tip_instantaneous_doppler_scale"]:.2f} Hz。'
             '这不是严格傅里叶带限；另检查全部采样Nyquist区间±100 kHz，以覆盖模型采样频带。', '',
             '固定10 GHz载频、碰撞频率2.4 GHz、厚度20 mm，扫描原六个fp点；每带分别取129、257、513个频率点。'
             '端点和中心频率同时与20层等参数TMM实现比较。该比较共享Drude物理假设，不是独立实测验证。', '',
             '## 📊 513点网格结果', '',
             '| 半频带 | fp (GHz) | 幅度峰峰差(dB) | 最大复相对差 |', '|---|---:|---:|---:|']
    for row in rows:
        last = row["grid_checks"][-1]
        label = '叶尖尺度' if row["band"].startswith('tip') else '±100 kHz'
        lines.append(f'| {label} | {row["fp_ghz"]:g} | {last["amplitude_span_db"]:.3e} | {last["max_complex_relative_difference"]:.3e} |')
    max_tip = max(r["grid_checks"][-1]["amplitude_span_db"] for r in rows if r["band"].startswith("tip"))
    max_all = max(r["grid_checks"][-1]["amplitude_span_db"] for r in rows)
    lines += ['', '## 📍 解释和边界', '',
              f'本组参数的叶尖尺度内，最大幅度峰峰变化为{max_tip:.3e} dB；整个采样频带内为{max_all:.3e} dB。'
              '这支持继续把恒定标量作为当前静止平板条件下的近似候选，而不是人为加强色散以制造可分类失真。'
              '尚未直接比较完整频率响应滤波后的分类结果，不能把平坦性检查写成已完成动态回波验证。', '',
              '原始JSON同时保存相位变化、去除线性相位后的残差和网格加密结果。'
              '整体相位斜率可能主要表现为时延，不自动等同于波形形状失真。', '',
              '结论仅适用于这些频率、碰撞参数、厚度和静止均匀几何；不推广到窄共振、不同厚度、其他剖面或时变介质。'
              '网格采样不是连续频率的严格误差界。等离子体的实际来源仍未建立。', '',
              '原始证据：`docs/validation/sideband_flatness/results.json`与`responses.npz`。', '']
    (ROOT/"docs/研究推进-边带检查-2026-08-29.md").write_text('\n'.join(lines), encoding="utf-8")
    print(json.dumps(dict(bands=bands, max_tip_amplitude_span_db=max_tip,
                         max_nyquist_amplitude_span_db=max_all,
                         max_uniform_tmm_relative_error=max(max(r["uniform_tmm_relative_errors"]) for r in rows)), indent=2))


if __name__ == "__main__":
    main()
