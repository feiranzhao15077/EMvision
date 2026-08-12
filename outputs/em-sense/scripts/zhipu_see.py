# -*- coding: utf-8 -*-
r"""智谱视觉直连封装（绕过 MCP，用于沙箱外的用户终端）。

复用已安装的 zhipu-vision MCP server 的函数（encode_image / call_zhipu），
不需要 Codex 重启或 MCP 注入。请在**你自己的 PowerShell 终端**运行
（本沙箱禁网，运行会报 WinError 10013）：

    & 'C:\Users\15077\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
      'outputs\em-sense\scripts\zhipu_see.py' `
      'outputs\em-sense\figures\fig40_snr_matched_control.png' `
      'outputs\em-sense\figures\fig33_hrrp_timevarying.png'

可选 --prompt "..." 自定义问题；--json 输出结构化结果。
单次最多 8 张图。输出会打印智谱返回的描述，复制粘贴回对话即可。
"""

import argparse
import base64
import importlib.util
import json
import pathlib
import sys

SERVER = pathlib.Path(
    r"C:\Users\15077\Documents\Codex\2026-08-04\qi\work\mcp_zhipu_vision\server.py")

DEFAULT_PROMPT = (
    "这里有若干张科研图。请按顺序对每一张图单独回答，格式为："
    "【第N张】1) 图的标题文字；2) 横纵坐标轴标签；3) 有几条曲线/图例，"
    "图例是否完整；4) 是否有裁剪、文字被遮挡、图例重叠、排版拥挤或"
    "中文字体渲染问题（无问题就写“无”）；5) 是否适合放入复试 PPT"
    "（适合 / 需修改，需修改时说明原因）。用中文回答。"
)


def _load_server():
    if not SERVER.is_file():
        sys.exit("找不到 zhipu server：%s" % SERVER)
    spec = importlib.util.spec_from_file_location("zhipu_server", SERVER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser(description="智谱视觉直连封装")
    ap.add_argument("images", nargs="+", help="本地图片路径，最多 8 张")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    mod = _load_server()
    contents = []
    for p in args.images[:8]:
        mime, data = mod.encode_image(p)
        uri = "data:%s;base64,%s" % (
            mime, base64.b64encode(data).decode("ascii"))
        contents.append({"type": "image_url", "image_url": {"url": uri}})
    result = mod.call_zhipu(contents, args.prompt)
    if args.json:
        print(json.dumps({"images": args.images[:8], "prompt": args.prompt,
                          "result": result}, ensure_ascii=False, indent=2))
    else:
        print(result)


if __name__ == "__main__":
    main()
