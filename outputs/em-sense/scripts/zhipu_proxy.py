r"""智谱视觉本地代理（一次启动，之后 Codex 可直接调用）。

在你的**自己的终端**运行（不要关窗口）：

    & 'C:\Users\15077\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
      'C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense\scripts\zhipu_proxy.py'

默认监听 http://127.0.0.1:8765（只绑定本机回环，外部不可访问）。
Codex 侧通过 GET /see?path=图1&path=图2&prompt=... 调用，返回 JSON。
可用 --port 改端口。停止：Ctrl+C。
"""

import argparse
import base64
import importlib.util
import json
import pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

SERVER = pathlib.Path(
    r"C:\Users\15077\Documents\Codex\2026-08-04\qi\work\mcp_zhipu_vision\server.py")

_MOD = None


def _load_server():
    global _MOD
    if _MOD is None:
        if not SERVER.is_file():
            raise RuntimeError("找不到 zhipu server：%s" % SERVER)
        spec = importlib.util.spec_from_file_location("zhipu_server", SERVER)
        _MOD = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_MOD)
    return _MOD


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/ping":
            self._send_json(200, {"ok": True})
            return
        if parsed.path != "/see":
            self._send_json(404, {"error": "not found"})
            return
        q = parse_qs(parsed.query)
        paths = [p for p in q.get("path", []) if p]
        if not paths:
            self._send_json(400, {"error": "缺少 path 参数"})
            return
        if len(paths) > 8:
            paths = paths[:8]
        prompt = (q.get("prompt") or [""])[0].strip()
        if not prompt:
            prompt = (
                "这里有若干张科研图。请按顺序对每一张图单独回答，格式为："
                "【第N张】1) 图的标题文字；2) 横纵坐标轴标签；3) 有几条曲线"
                "/图例，图例是否完整；4) 是否有裁剪、文字被遮挡、图例重叠、"
                "排版拥挤或中文字体渲染问题（无问题就写“无”）；5) 是否适合"
                "放入复试 PPT（适合 / 需修改，需修改时说明原因）。用中文回答。"
            )
        try:
            mod = _load_server()
            contents = []
            for p in paths:
                mime, data = mod.encode_image(p)
                uri = "data:%s;base64,%s" % (
                    mime, base64.b64encode(data).decode("ascii"))
                contents.append({"type": "image_url",
                                 "image_url": {"url": uri}})
            result = mod.call_zhipu(contents, prompt)
            self._send_json(200, {"images": paths, "result": result})
        except Exception as e:
            self._send_json(500, {"error": str(e), "images": paths})


def main():
    ap = argparse.ArgumentParser(description="智谱视觉本地代理")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("zhipu-proxy listening on http://127.0.0.1:%d （Ctrl+C 停止）"
          % args.port, flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("已停止")


if __name__ == "__main__":
    main()
