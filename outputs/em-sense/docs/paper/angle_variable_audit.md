# P 因素角度变量核验

## 结论

当前正文“俯仰角”可暂时保留，但建议作者在最终投稿前确认术语。源代码变量为 `beta`，配置变量为 `beta_deg`，代码中文注释将其称为“俯仰角”；但实现中没有独立的三维欧拉角变换，而是将 beta 作为旋翼姿态/视线投影参数直接进入 sin(beta)。

| 问题 | 核验结果 | 证据 |
|---|---|---|
| 源代码变量名 | `beta`；范围配置为 `beta_deg`；潜变量记录为 `beta_rad` | `src/micro_doppler.py`；`src/cross_generator.py`；`src/robustness_diagnostics.py` |
| 几何作用 | 进入叶片径向投影 p(t)=sin(beta)cos(...)，并进入旋翼中心距离表达式 | `src/micro_doppler.py` |
| 参考平面/轴 | 源码未给出独立坐标系定义或欧拉角旋转矩阵；beta 是相对于模型径向投影的标量姿态参数 | `src/micro_doppler.py`；`src/cross_generator.py` |
| 是否是 pitch | 代码注释和项目中文说明称“俯仰角”，但未用 `pitch_deg` 命名 | `src/recognition_data.py` |
| 是否是 tilt/inclination | 公式结构具有一般姿态/倾角参数特征；当前源码不足以证明其为严格三维旋翼盘倾角 | 同上 |
| 当前“俯仰角”是否严格无歧义 | WARNING：需作者确认 | 变量命名支持“俯仰角”，几何定义仍不够显式 |

本轮不擅自把“俯仰角”改成“倾角”，因为代码注释和冻结协议均使用“俯仰角”。建议作者在投稿前补充 beta 的参考方向；若确认其物理含义是旋翼盘相对视线的倾角，则全篇统一改为“倾角”。

`ANGLE AUDIT STATUS = WARNING — AUTHOR REVIEW REQUIRED`
