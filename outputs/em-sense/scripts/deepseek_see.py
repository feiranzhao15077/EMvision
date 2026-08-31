# -*- coding: utf-8 -*-
r"""DeepSeek 视觉直连封装（deepseek-v4-flash-vision-exp）。

读取本机 C:\Users\15077\.codex\config.toml 中的 experimental_bearer_token
（DeepSeek provider 已配置的 key），用 OpenAI 兼容 Chat Completions 接口做
图片质检，命令行接口与 zhipu_see.py 保持一致，便于随时切换通道：

    & 'C:\Users\15077\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
      'outputs\em-sense\scripts\deepseek_see.py' `
      'outputs\em-sense\figures\fig47_openems_crosscheck.png' `
      'outputs\em-sense\figures\fig48_openems_plasma_shell.png'

可选参数：
    --prompt "..."        自定义问题（默认按图逐张回答 PPT 质检问题）
    --json                输出结构化 JSON（含图片清单与 token 用量）
    --model NAME          默认 deepseek-v4-flash-vision-exp
    --max-tokens N        默认 8000
    --think               开启思考模式（默认关闭，质检更快更省 token）
    --base-url URL        默认 https://api.deepseek.com/chat/completions

环境变量 DEEPSEEK_API_KEY 可覆盖 config.toml 中的 key（不写在脚本里）。
单次最多 8 张图；内联 base64 请求体上限约 48 MiB，超出会报错。
"""

import argparse
import base64
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

try:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
except Exception:
    pass

CONFIG_TOML = pathlib.Path(r"C:\Users\15077\.codex\config.toml")
DEFAULT_MODEL = "deepseek-v4-flash-vision-exp"
DEFAULT_URL = "https://api.deepseek.com/chat/completions"
DEFAULT_PROMPT = (
    "这里有若干张科研图。请按顺序对每一张图单独回答，格式为："
    "【第N张】1) 图的标题文字；2) 横纵坐标轴标签；3) 有几条曲线/图例，"
    "图例是否完整；4) 是否有裁剪、文字被遮挡、图例重叠、排版拥挤或"
    "中文字体渲染问题（无问题就写“无”）；5) 是否适合放入复试 PPT"
    "（适合 / 需修改，需修改时说明原因）。用中文回答。"
)


def _load_api_key():
    env_key = __import__("os").environ.get("DEEPSEEK_API_KEY", "").strip()
    if env_key:
        return env_key
    if not CONFIG_TOML.is_file():
        sys.exit("找不到 config.toml：%s（可用环境变量 DEEPSEEK_API_KEY 提供 key）" % CONFIG_TOML)
    text = CONFIG_TOML.read_text(encoding="utf-8", errors="replace")
    m = re.search(r'experimental_bearer_token\s*=\s*"([^"]+)"', text)
    if not m:
        sys.exit("config.toml 中未找到 experimental_bearer_token，请在环境变量 DEEPSEEK_API_KEY 提供 key")
    return m.group(1).strip()


def _mime_for(path):
    ext = pathlib.Path(path).suffix.lower().lstrip(".")
    return {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "gif": "image/gif",
        "webp": "image/webp",
    }.get(ext, "image/png")


def build_contents(image_paths, prompt):
    contents = [{"type": "text", "text": prompt}]
    for p in image_paths:
        data = pathlib.Path(p).read_bytes()
        b64 = base64.b64encode(data).decode("ascii")
        contents.append({
            "type": "image_url",
            "image_url": {"url": "data:%s;base64,%s" % (_mime_for(p), b64)},
        })
    return contents


def call_deepseek(contents, prompt, api_key, model, base_url, max_tokens, think):
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": contents}],
        "max_tokens": max_tokens,
    }
    if not think:
        payload["thinking"] = {"type": "disabled"}
    req = urllib.request.Request(
        base_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer %s" % api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser(description="DeepSeek 视觉直连封装")
    ap.add_argument("images", nargs="+", help="本地图片路径，最多 8 张")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--max-tokens", type=int, default=8000)
    ap.add_argument("--think", action="store_true")
    ap.add_argument("--base-url", default=DEFAULT_URL)
    args = ap.parse_args()

    images = args.images[:8]
    api_key = _load_api_key()
    contents = build_contents(images, args.prompt)
    try:
        result = call_deepseek(
            contents, args.prompt, api_key,
            args.model, args.base_url, args.max_tokens, args.think,
        )
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        sys.exit("HTTP %s: %s" % (e.code, body))
    except urllib.error.URLError as e:
        sys.exit("网络错误：%s" % e.reason)

    if args.json:
        print(json.dumps({
            "images": images,
            "prompt": args.prompt,
            "model": args.model,
            "result": result,
        }, ensure_ascii=False, indent=2))
        return

    try:
        message = result["choices"][0]["message"]
        text = message.get("content") or ""
        reasoning = message.get("reasoning_content") or ""
    except (KeyError, IndexError, TypeError):
        text = json.dumps(result, ensure_ascii=False, indent=2)
        reasoning = ""
    if reasoning:
        print("[reasoning]\n%s\n" % reasoning.strip())
    print(text.strip() if text.strip() else "(模型未输出可见内容，可能 max_tokens 仍不足)")
    usage = result.get("usage")
    if usage:
        print("\n[usage] %s" % json.dumps(usage, ensure_ascii=False))


if __name__ == "__main__":
    main()
