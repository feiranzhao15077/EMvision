# 论文版图包清单（paper_figures/，300 dpi）

> 用途：期刊投稿图件。源图为 `figures/` 工程图（EMVISION_FIG_DPI=300
> 重渲染）；拼版图由 build_paper_figures.py 组装；图注见论文初稿
> 「图注」节。fig47/48 依赖 openEMS 运行时，当前沿用 150 dpi 资产，
> 恢复运行时后以 300 dpi 重渲染替换。

| 论文图号 | 文件 | 源图/来源 | 像素 (W×H) | dpi | 备注 |
|---|---|---|---|---|---|
| 图1 | fig01_pipeline.png | README Mermaid 转绘 | 2130×2730 | 300 | 矢量绘制 |
| 图2 | fig02_sheath_regions.png | fig17+fig14 | 5444×1504 | 300 | 拼版 (a)(b) |
| 图3 | fig03_real_case_71km.png | fig18 | 2374×1236 | 300 | — |
| 图4 | fig04_recognition_baseline.png | fig22 | 1743×1511 | 300 | — |
| 图5 | fig05_recognition_degradation.png | fig27 | 2343×1438 | 300 | — |
| 图6 | fig06_dual_protocol.png | fig39 | 3873×1451 | 300 | — |
| 图7 | fig07_snr_matched.png | fig40 | 2315×1409 | 300 | — |
| 图8 | fig08_hrrp_vs_md.png | fig33 | 4473×1404 | 300 | — |
| 图9 | fig09_shell_fullwave.png | fig34+fig47+fig48 | 6219×1417 | 300 | 拼版 (a)(b)(c)；fig47/48 源 150 dpi |
| 图10 | fig10_3d_recognition.png | fig44 | 4591×1438 | 300 | — |
| 图11 | fig11_cst_multifreq.png | CST 多频点 （cst_multi_freq_crosscheck.json） | 2100×930 | 300 | 期刊版：原生 GetList 提取 |
| 图12 | fig12_cst_pol_elev.png | 双极化/俯仰 （cst_stage2_crosscheck.json） | 2100×930 | 300 | 期刊版 |
| 图13 | fig13_cst_recognition.png | CST 全波识别外验 （cst_3d_recognition.json） | 2100×930 | 300 | 期刊版 |

