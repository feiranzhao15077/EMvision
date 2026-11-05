# 公式与单位核验

| Formula | Source implementation | Audit result |
|---|---|---|
| εr(ω)=1−ωp²/(ω²+iωνc) | `src/fdtd_plasma.py:24–26` | PASS |
| ωp=2πfp | `src/sheath_microdoppler.py:29–31` | PASS |
| νc=2πfν | `src/sheath_microdoppler.py:29–31` | PASS |
| y(t)=a·s(t)+n(t) | `src/sheath_microdoppler.py:6,44–46` 与冻结协议 | PASS |
| a=T(f0)² | `src/sheath_microdoppler.py:44–46` | PASS |
| A=−10log10|T(f0)|⁴ | `src/sheath_microdoppler.py:37–41` | PASS |
| σn=sqrt(Pref/(2·10^(SNRref/10))) | `src/experiment_protocol.py:14–18` | PASS |

## 时间约定

`src/sheath_microdoppler.py:28` 明确采用 exp(−iωt) 约定；正文 Drude 表达式与代码一致。双程回波使用 T²，功率衰减使用 |T|⁴，dB 定义与 `round_trip_atten_db` 一致。

## 单位

正文中的 GHz、Hz、m、dB 和 % 与冻结协议一致。最终排版时应将变量和单位保持在数学环境中，避免 Word 转换后出现字面式“(f0=10,GHz)”。

`FORMULA AUDIT STATUS = PASS`
