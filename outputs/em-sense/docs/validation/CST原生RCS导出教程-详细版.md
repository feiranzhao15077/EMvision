> **历史资料提示（2026-08-28/29修订）**：此文件保留原过程记录，不能作为当前数值或结论依据。PO积分、噪声协议及CST外验已修订/撤回，请以当前论文v6和docs/修订结果-2026-08-28.md为准。

# CST 原生 RCS 导出教程（详细版，逐点击路径）

> 目标：对 `D:\cst_work\rcs_f6.cst`、`rcs_f8.cst`、`rcs_f10.01.cst`、
> `rcs_f12.cst`、`rcs_f14.cst` 五个工程，用 CST 2024 界面原生导出
> **θ=90°、φ=0~350°（10° 步进，共 36 点）** 的单站 RCS
> （文件表头含 `Abs(RCS)[dB(m^2)]`）。
> 每个频点约 1 分钟；10.01 GHz 已有一份原生文件，可跳过。

---

## 一、准备（先做一次）

1. 确认五个工程都在 `D:\cst_work\` 下，且每个 `.cst` 旁边有同名文件夹：
   ```
   D:\cst_work\rcs_f6.cst        + 文件夹 rcs_f6\
   D:\cst_work\rcs_f8.cst        + 文件夹 rcs_f8\
   D:\cst_work\rcs_f10.01.cst    + 文件夹 rcs_f10.01\
   D:\cst_work\rcs_f12.cst       + 文件夹 rcs_f12\
   D:\cst_work\rcs_f14.cst       + 文件夹 rcs_f14\
   ```
   **不要**把 `.cst` 单独移动或改文件夹名。

2. 启动 CST：双击桌面快捷方式 **“CST Studio Suite 2024”**
   （或开始菜单 → CST Studio Suite 2024 → CST Studio Suite 2024）。
   等主窗口出现。

3. 如果启动时弹出 Update Manager 的
   “License details are required to check for updates” 窗口：
   **直接点关闭/×**。这是已知的配置弹窗，不是错误，不影响使用。

---

## 二、打开工程（每频点重复）

1. 主窗口左上角：**File** → **Open…**
2. 在文件对话框里进入 `D:\cst_work\`，选中 `rcs_f6.cst`，点 **Open**。
3. 如果弹“是否保存当前工程？”→ 选 **不保存**。
4. 如果弹“结果已过期 / 需要重建？”→ 选 **不重建 / 保留现有结果**。
   （这些工程刚求解保存过，结果是最新的。）

打开后：
- 左侧竖排面板叫 **Navigation Tree（导航树）**；
- 中间是 3D 模型视图（会显示四旋翼 STL 模型）；
- 右侧/下方有消息栏和结果区。

---

## 三、选中远场结果（每频点）

1. 在导航树里找到 **Farfields** 一节（通常位于 “2D/3D Results” 或
   “Farfields” 分组下）。
2. 点击 **Farfields** 前的 **小箭头/加号** 展开它。
3. 单击选中该频点的结果条目：

   | 工程 | 要选中的条目（在 Farfields 下） |
   | --- | --- |
   | rcs_f6.cst | `6 [pw]` |
   | rcs_f8.cst | `8 [pw]` |
   | rcs_f10.01.cst | `farfield (f=10.01) [pw]` |
   | rcs_f12.cst | `12 [pw]` |
   | rcs_f14.cst | `14 [pw]` |

   ⚠️ **注意**：导航树里可能还有 `Field Monitors\farfield (f=10.01)`，
   那是“监视器定义”，**不是结果**，不要选它；要选 `Farfields` 下面的。

选中后，右侧结果区应显示该远场结果（或可以开始画图的状态）。

---

## 四、画极坐标 RCS 图（关键步骤）

保持上一步的远场结果仍被选中，然后：

1. 主窗口顶部功能区，点 **Post Processing** 页签。
2. 在该页签的 **Plot** 组里，点 **Plot…** 按钮
   （有些版本按钮叫 “Plot”，点击后出现设置对话框）。

   > 备选方法：在导航树里**右键**选中的远场结果 →
   > 菜单里选 **Plot**（或 **1D Plot / Polar**）。

3. 在 **Plot** 设置对话框中，逐项设置：

   | 设置项 | 填什么 | 说明 |
   | --- | --- | --- |
   | Plot Type | **Polar** | 极坐标图 |
   | Vary | **phi** | 变化角度 = φ |
   | Theta | **90** | 固定 θ=90°（水平面） |
   | Step | **10** | φ 每 10° 一个点 |
   | Frequency | **6**（或 8 / 10.01 / 12 / 14） | 必须等于该工程频点 |
   | Plot Mode | **RCS** | 显示 RCS |
   | Scale / DB Unit | dB（默认） | 对数显示 |

4. 点 **OK**（或 Apply）出图。

出图后会出现一个**极坐标图窗口**：
- 极角应为 0°~350°，每 10° 一个刻度，共 36 点；
- 半径方向是 RCS（dBsm），数值大致在 -15 ~ -45 dB 之间；
- 图下方会显示主瓣方向、3dB 角宽等次要参数（正常现象）。

> 如果图里不是 36 点、或 θ 不是 90°，回到本步重新设置。

---

## 五、导出 XY 数据（核心步骤）

1. **先点击极坐标图窗口**（点它的标题栏或图内任意处），
   确保它是当前激活窗口。
   ⚠️ 不激活图窗口直接导出，会报 “No plot data available for export”。

2. 在**图窗口内部点右键**，菜单中选：
   **Export → XY Data Exchange…**

   > 如果右键菜单里没有，试试：
   > - 图窗口标题栏右侧的导出图标；
   > - 顶部功能区 **Results / Post Processing** 页签里的 **Export** 按钮。

3. 在弹出的 **Export XY Data** 对话框中：
   - 保存位置：`D:\cst_work\`
   - 文件名：严格按下面命名
   - 文件类型：**ASCII**（默认）

4. 点 **保存 / OK**。

5. **顺手验证**：用记事本打开刚导出的文件，前几行应形如：
   ```
   Theta [deg.]  Phi   [deg.]  Abs(RCS )[dB(m^2)]   Abs(Theta)[dB(m^2)]  Phase(Theta)[deg.]  Abs(Phi  )[dB(m^2)]  Phase(Phi  )[deg.]  Ax.Ratio[dB    ]
   ---------------------------------------------------------------------------------------------------------------------------------------------------------
     90.000           0.000           -2.426e+01          -2.426e+01             109.582          -6.366e+01             107.976           4.000e+01
     90.000          10.000           -2.976e+01          -3.338e+01             173.511          -3.223e+01             334.584           1.564e+01
   ```
   确认：表头含 `Abs(RCS)[dB(m^2)]`，且数据行 Theta 全是 `90.000`。

---

## 六、五个频点的文件命名（照抄）

全部放到 `D:\cst_work\`：

| 频点 | 工程 | 导出文件名 |
| --- | --- | --- |
| 6 GHz | rcs_f6.cst | `native_rcs_6.txt` |
| 8 GHz | rcs_f8.cst | `native_rcs_8.txt` |
| 10.01 GHz | rcs_f10.01.cst | `native_rcs_10.01.txt`（已有，可跳过/覆盖） |
| 12 GHz | rcs_f12.cst | `native_rcs_12.txt` |
| 14 GHz | rcs_f14.cst | `native_rcs_14.txt` |

完成清单（可打勾）：
- [ ] `D:\cst_work\native_rcs_6.txt`
- [ ] `D:\cst_work\native_rcs_8.txt`
- [ ] `D:\cst_work\native_rcs_10.01.txt`
- [ ] `D:\cst_work\native_rcs_12.txt`
- [ ] `D:\cst_work\native_rcs_14.txt`

---

## 七、导出完成后

告诉我一声（或直接说“导好了”），我会：
1. 解析 5 个 txt 的第 3 列 `Abs(RCS)[dB(m^2)]`（θ=90、φ=0~350，36 点）；
2. 与现有 `.fie` 标定值逐角对比，给出差异表；
3. 把 JSON / 技术报告 / 证据链里的数值换成（或对照）原生值；
4. 把 txt 归档进 `outputs/em-sense/cst_work/multifreq/` 并提交 git。

---

## 八、常见问题排查

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 导出报 “No plot data available for export” | 当前激活的不是极坐标图窗口 | 点一下图窗口，再右键导出 |
| 文件里 Theta 不是 90.000 | 画图时 Theta 没设 90 | 重新画图，确认 Theta=90、Vary=phi |
| 文件里 φ 不是 0~350 步进 10 | Step 没设 10 或 Vary 设成 theta | 重新画图 |
| 右键没有 “XY Data Exchange” | 右键位置不对（在导航树/3D 视图上右键了） | 必须在**图窗口内部**右键 |
| 找不到 Farfields 或 `6 [pw]` | 工程打开错 / 结果没展开 | 确认打开的是 rcs_f6.cst；点 Farfields 前箭头展开 |
| 打开工程弹 Update Manager | 配置弹窗 | 直接关掉 |
| 弹“结果过期/重建” | 误报 | 选不重建，用现有结果 |
| 导出文件数值全是 -3e+01 附近 | 正常（RCS 在 -15~-45 dB 之间） | 无需处理 |
