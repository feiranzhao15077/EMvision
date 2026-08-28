> **历史资料提示（2026-08-28/29修订）**：此文件保留原过程记录，不能作为当前数值或结论依据。PO积分、噪声协议及CST外验已修订/撤回，请以当前论文v6和docs/修订结果-2026-08-28.md为准。

# CST 原生 RCS 导出教程（GUI “Export → XY Data Exchange”）

> 目的：对 6/8/10.01/12/14 GHz 五个工程，用 CST 界面原生导出
> θ=90°、φ=0~350°（10° 步进）的单站 RCS（Abs(RCS)[dB(m^2)]），
> 替代自动化无法复现的原生逐角导出，供程序化解析入库。
> 预计每个频点约 1 分钟。

## 0. 前提

- 打开 CST Studio Suite 2024（桌面快捷方式“CST Studio Suite 2024”，
  指向 E:\CST）。
- 五个工程已求解并保存，路径如下（每个 `.cst` 旁有同名文件夹，**不要分开移动**）：

| 频点 | 工程文件 | 导航树中的远场结果 |
| --- | --- | --- |
| 6 GHz | `D:\cst_work\rcs_f6.cst` | `Farfields\6 [pw]` |
| 8 GHz | `D:\cst_work\rcs_f8.cst` | `Farfields\8 [pw]` |
| 10.01 GHz | `D:\cst_work\rcs_f10.01.cst` | `Farfields\farfield (f=10.01) [pw]` |
| 12 GHz | `D:\cst_work\rcs_f12.cst` | `Farfields\12 [pw]` |
| 14 GHz | `D:\cst_work\rcs_f14.cst` | `Farfields\14 [pw]` |

- 如果打开时弹出 Update Manager“License details are required…”窗口，
  **直接关掉**即可（已知的配置弹窗，不是错误）。
- 如果提示“结果需要重建/过期”，**选不重建**（保存的结果是新的）。

## 1. 打开工程（每个频点重复）

1. `File → Open…`
2. 选择 `D:\cst_work\rcs_f6.cst`，点 Open。
3. 若询问是否保存当前工程，选“不保存”。

## 2. 选中远场结果

1. 在左侧 **Navigation Tree（导航树）** 展开 `Farfields`。
2. 选中该频点的结果（6 GHz 选 `6 [pw]`，见上表）。
3. 确认右侧显示的是远场结果（不是 `Field Monitors` 下的监视器定义）。

## 3. 画极坐标 RCS 图（关键，决定导出内容）

1. 保持远场结果处于选中状态。
2. 在功能区 **Post Processing** 页签（或右键结果 → Plot）点击 **Plot**，
   打开 “Plot” 设置对话框。
3. 按以下设置：
   - **Plot Type**：`Polar`
   - **Vary**：`phi`（角度 2 变化）
   - **Theta**：`90`（固定角度 1 = 90°）
   - **Step**：`10`
   - **Set Frequency**：该频点的频率（6 / 8 / 10.01 / 12 / 14 GHz）
   - **Plot Mode**：`RCS`
   - **Scale**：dB（默认即可，DBUnit 0）
4. 点 OK/Plot，出现**极坐标 RCS 图窗口**。

> 检查：图上横坐标（极角）应是 0~350°，间隔 10°，共 36 点。
> 如果图里不是这样，说明设置不对，回到第 3 步修改。

## 4. 导出 XY 数据（核心步骤）

1. **点击极坐标图窗口，使它成为当前激活窗口**（这一步不能省，
   否则会报 “No plot data available for export”）。
2. 在该图窗口内**右键**，菜单里选：
   `Export → XY Data Exchange…`
   （CST 2024 里也可以在 1D 图窗口标题栏右侧找导出图标，
   或主菜单 `Results/Post Processing → Export`。）
3. 在弹出的 “Export XY Data” 对话框中：
   - 保存位置：`D:\cst_work\`
   - 文件名：`native_rcs_6.txt`（严格按此命名，见下表）
   - 格式：**ASCII**（默认即可）
4. 点保存/OK。
5. 用记事本打开文件，确认开头形如：
   ```
   Theta [deg.]  Phi   [deg.]  Abs(RCS )[dB(m^2)]   ...
   ------------------------------------------------------------
     90.000           0.000           -2.4e+01   ...
     90.000          10.000           -2.9e+01   ...
   ```
   表头含 `Abs(RCS)[dB(m^2)]` 且 Theta=90 即成功。

## 5. 五个频点文件命名

全部导出到 `D:\cst_work\`，文件名：

| 频点 | 导出文件名 |
| --- | --- |
| 6 GHz | `native_rcs_6.txt` |
| 8 GHz | `native_rcs_8.txt` |
| 10.01 GHz | `native_rcs_10.01.txt`（已导出一份，可覆盖或跳过） |
| 12 GHz | `native_rcs_12.txt` |
| 14 GHz | `native_rcs_14.txt` |

## 6. 完成后

导出完成后告诉我（或直接说“导好了”），我会：
1. 解析 5 个 txt 的 `Abs(RCS)[dB(m^2)]` 列（θ=90、φ=0~350）；
2. 与现有 `.fie` 标定值逐角对比；
3. 把 JSON、技术报告、证据链里的数值换成/对照原生值；
4. 归档 txt 进 `cst_work/multifreq/` 并提交。

## 常见问题

| 现象 | 原因与处理 |
| --- | --- |
| “No plot data available for export” | 当前激活的不是极坐标图窗口；点一下图窗口再导出。 |
| 导出文件里 Theta 不是 90 | 画图时 Theta 设错；重新画图并确认 Theta=90、Vary=phi。 |
| 找不到 “XY Data Exchange” | 右键 1D 图窗口内部；或功能区 Results/Post Processing 的 Export 按钮。 |
| 导航树里没有 `6 [pw]` | 确认打开的是 `rcs_f6.cst`，且 `Farfields` 已展开；结果可能折叠，点开 `Farfields` 前的箭头。 |
| Update Manager 弹窗 | 关掉即可（配置问题，非建模错误）。 |
| 提示重建网格/结果 | 选不重建；保存的结果是新的。 |
