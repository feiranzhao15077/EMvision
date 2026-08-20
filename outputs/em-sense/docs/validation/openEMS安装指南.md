# openEMS 手动安装指南（Windows 64 位）

> 目的：为 EMVision 装一个独立的免费全波 FDTD 求解器（openEMS），
> 用于 3D 交叉验证（PEC 球 RCS vs Mie 解析解 → Drude 共形壳）。
> 本文档面向"用户手动安装"（沙箱内无法下载 GitHub 大文件）。

## 0. 版本选型（重要）

| openEMS 版本 | 配套 Python | 建议 |
| --- | --- | --- |
| v0.0.36 RC-2 (MSVC)（GitHub 标记 Latest，资产名 `openEMS_x64_v0.0.35-110-g782a738_msvc.zip`） | 3.10 / 3.11 | ✅ 推荐（稳定） |
| v0.37.0-rc1（`openEMS_x64_v0.37.0-rc1_msvc.zip`） | 3.13 / 3.14 | 备选（RC，Python 版本较新） |

结论：装 **Python 3.11（64 位）** + **openEMS v0.0.35-110 MSVC 包**。

## 第 1 步：安装 Python 3.11（64 位）

1. 打开下载页：<https://www.python.org/downloads/release/python-3119/>
   （直链：<https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe>）
2. 运行安装程序，**务必勾选 "Add python.exe to PATH"**，点 Install Now。
3. 新开一个 PowerShell 窗口验证：
   ```powershell
   python --version
   ```
   应显示 `Python 3.11.9`。

## 第 2 步：下载并解压 openEMS

1. 打开发布页：<https://github.com/thliebig/openEMS-Project/releases>
2. 下载 Latest 版本的 zip：`openEMS_x64_v0.0.35-110-g782a738_msvc.zip`（约 51 MB）。
3. 解压到 `C:\opt\openEMS`，确保 `C:\opt\openEMS\openEMS.exe` 直接存在
   （若解压出嵌套文件夹，把里面的内容移到 `C:\opt\openEMS` 根目录）。
4. 打开 `C:\opt\openEMS\python` 文件夹，看 wheel 文件名：
   - 文件名含 `cp311` → 用 Python 3.11（推荐）；
   - 文件名含 `cp310` → 改装 Python 3.10（其余步骤相同）。

## 第 3 步：设置环境变量

```powershell
setx OPENEMS_INSTALL_PATH "C:\opt\openEMS"
```

设置后**新开一个 PowerShell** 使变量生效。

## 第 4 步：安装依赖与 openEMS wheel

```powershell
python -m pip install numpy scipy h5py matplotlib
cd C:\opt\openEMS\python
Get-ChildItem *.whl | ForEach-Object { python -m pip install $_.FullName }
```

国内网络 pip 慢时，可在每条 pip 命令末尾加：
`-i https://pypi.tuna.tsinghua.edu.cn/simple`

## 第 5 步：验证安装

```powershell
python -c "from openEMS import openEMS; from CSXCAD import ContinuousStructure; print('openEMS OK')"
```

输出 `openEMS OK` 即安装成功。

## 第 6 步：回传给 Codex 的信息

把下面三条命令的输出贴回来：

```powershell
python --version
python -c "import os; print(os.environ.get('OPENEMS_INSTALL_PATH'))"
python -c "from openEMS import openEMS; print(openEMS.__file__)"
```

确认后，下一步我会写好 PEC 球 RCS 交叉验证脚本（openEMS vs 自研 Mie），
跑通后推进到 Drude 等离子体共形壳与四旋翼。
