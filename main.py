"""
CrossClip - 跨平台剪切板同步工具
==================================
Windows Server: 提供 RESTful API，配合 iPhone 快捷指令实现局域网剪切板文本互传。

用法:
    python main.py              # 控制台模式（带日志）
    pythonw tray_app.py         # 托盘模式（无控制台窗口）
    start.bat                   # 一键启动
"""

import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
import pyperclip
import socket
import sys
import os
import time
import collections
from datetime import datetime


# ── 编码：强制 UTF-8 ──────────────────────────────────────────
# 确保在 Windows 控制台和网络传输中正确显示中文
if sys.platform == "win32":
    try:
        # 控制台输出 UTF-8
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


# ── 剪切板历史记录 ────────────────────────────────────────────
class ClipHistory:
    """内存中的剪切板历史记录（最近 N 条，去重）"""

    def __init__(self, max_size: int = 50):
        self._items: collections.deque = collections.deque(maxlen=max_size)
        self._max_size = max_size

    def add(self, text: str, source: str = "local") -> None:
        """添加一条记录，去重（相同内容不重复添加）"""
        text = text.strip()
        if not text:
            return
        # 去重：如果和最新一条相同则不添加
        if self._items and self._items[0]["text"] == text:
            self._items[0]["time"] = datetime.now().isoformat()
            self._items[0]["source"] = source
            return
        self._items.appendleft({
            "text": text,
            "time": datetime.now().isoformat(),
            "source": source,
            "length": len(text),
        })

    def get_all(self, limit: int = 20) -> list[dict]:
        """获取最近 N 条记录"""
        return list(self._items)[:limit]

    def clear(self) -> None:
        """清空历史"""
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)


# 全局历史记录实例
clip_history = ClipHistory(max_size=50)


# ── FastAPI 应用 ──────────────────────────────────────────────
app = FastAPI(
    title="CrossClip",
    description="跨平台剪切板同步工具 - Windows ↔ iPhone",
    version="1.0.0",
)

# 跨域：允许局域网内所有来源访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── 数据模型 ──────────────────────────────────────────────────
class PushRequest(BaseModel):
    """POST /push 请求体"""
    text: str


class ClipboardResponse(BaseModel):
    """通用响应"""
    text: str
    status: str = "ok"


# ── API 接口 ──────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root():
    """
    仪表盘首页：显示服务状态、IP 地址、iPhone 配置指南。
    浏览器访问此页面即可获取所有配置信息。
    """
    ips = get_all_local_ips()
    primary_ip = ips[0] if ips else "127.0.0.1"

    # 生成 IP 列表 HTML
    ip_list_html = ""
    for ip in ips:
        ip_list_html += f"""
        <div class="ip-card">
            <span class="ip-addr">http://{ip}:8000</span>
            <button class="btn btn-sm" onclick="copyToClipboard('http://{ip}:8000')">📋 复制</button>
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CrossClip - 跨平台剪切板同步</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
            padding: 20px;
        }}
        .container {{ max-width: 700px; margin: 0 auto; }}
        .card {{
            background: white;
            border-radius: 16px;
            padding: 28px;
            margin-bottom: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.15);
        }}
        h1 {{
            font-size: 28px;
            color: #667eea;
            margin-bottom: 8px;
            text-align: center;
        }}
        .subtitle {{ text-align: center; color: #888; margin-bottom: 24px; font-size: 14px; }}
        .status-row {{
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 16px;
            font-size: 15px;
        }}
        .status-dot {{
            width: 12px; height: 12px;
            border-radius: 50%;
            background: #4caf50;
            animation: pulse 2s infinite;
        }}
        @keyframes pulse {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0.4; }}
        }}
        .section-title {{
            font-size: 18px;
            font-weight: 600;
            color: #444;
            margin: 20px 0 12px 0;
            padding-bottom: 8px;
            border-bottom: 2px solid #f0f0f0;
        }}
        .ip-card {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: #f8f9ff;
            border: 1px solid #e0e3ff;
            border-radius: 10px;
            padding: 12px 16px;
            margin-bottom: 8px;
        }}
        .ip-addr {{
            font-family: "SF Mono", "Consolas", "Courier New", monospace;
            font-size: 15px;
            color: #667eea;
            font-weight: 500;
        }}
        .btn {{
            background: #667eea;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 13px;
            transition: background 0.2s;
        }}
        .btn:hover {{ background: #5a6fd6; }}
        .btn-sm {{ padding: 5px 12px; font-size: 12px; }}
        .api-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 12px;
        }}
        .api-table th, .api-table td {{
            text-align: left;
            padding: 10px 14px;
            border-bottom: 1px solid #f0f0f0;
            font-size: 14px;
        }}
        .api-table th {{ background: #fafafa; font-weight: 600; color: #555; }}
        .method-badge {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 700;
            color: white;
        }}
        .method-get {{ background: #4caf50; }}
        .method-post {{ background: #ff9800; }}
        .steps {{ padding-left: 20px; line-height: 2; }}
        .steps li {{ margin-bottom: 8px; }}
        .highlight {{
            display: inline-block;
            background: #fff3cd;
            padding: 2px 8px;
            border-radius: 4px;
            font-family: monospace;
            font-size: 13px;
        }}
        .warn-box {{
            background: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 14px 18px;
            border-radius: 0 8px 8px 0;
            margin-top: 16px;
            font-size: 14px;
            line-height: 1.6;
        }}
        .warn-box strong {{ color: #856404; }}
        .footer {{
            text-align: center;
            color: rgba(255,255,255,0.7);
            font-size: 12px;
            margin-top: 20px;
        }}
        .clip-preview {{
            background: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 8px;
            padding: 12px;
            margin-top: 8px;
            max-height: 120px;
            overflow-y: auto;
            font-size: 14px;
            word-break: break-all;
        }}
        .empty-state {{
            text-align: center;
            color: #aaa;
            padding: 20px;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">

        <!-- 状态卡片 -->
        <div class="card">
            <h1>🔗 CrossClip</h1>
            <p class="subtitle">跨平台剪切板同步工具 · Windows ↔ iPhone</p>

            <div class="status-row">
                <div class="status-dot"></div>
                <span>服务运行中 · 端口 8000</span>
            </div>

            <div class="section-title">🌐 局域网地址</div>
            {ip_list_html if ip_list_html else '<div class="empty-state">未检测到局域网 IP</div>'}

            <div class="section-title">📋 当前剪切板</div>
            <div class="clip-preview" id="clipPreview">加载中...</div>
            <button class="btn" onclick="refreshClip()" style="margin-top:8px;">🔄 刷新</button>
        </div>

        <!-- API 文档卡片 -->
        <div class="card">
            <div class="section-title">📡 API 接口</div>
            <table class="api-table">
                <tr>
                    <th>接口</th>
                    <th>方法</th>
                    <th>说明</th>
                    <th>iPhone 用法</th>
                </tr>
                <tr>
                    <td><code>/push</code></td>
                    <td><span class="method-badge method-post">POST</span></td>
                    <td>写入剪切板</td>
                    <td>📤 发送到电脑</td>
                </tr>
                <tr>
                    <td><code>/pull</code></td>
                    <td><span class="method-badge method-get">GET</span></td>
                    <td>读取剪切板</td>
                    <td>📥 从电脑接收</td>
                </tr>
                <tr>
                    <td><code>/status</code></td>
                    <td><span class="method-badge method-get">GET</span></td>
                    <td>健康检查</td>
                    <td>调试用</td>
                </tr>
                <tr>
                    <td><code>/history</code></td>
                    <td><span class="method-badge method-get">GET</span></td>
                    <td>历史记录</td>
                    <td>查看过往剪切板</td>
                </tr>
                <tr>
                    <td><code>/docs</code></td>
                    <td><span class="method-badge method-get">GET</span></td>
                    <td>API 文档</td>
                    <td>Swagger UI</td>
                </tr>
            </table>
        </div>

        <!-- iPhone 配置指南卡片 -->
        <div class="card">
            <div class="section-title">📱 iPhone 快捷指令配置</div>
            <p style="margin-bottom:12px;color:#666;">
                无需安装 App！用 iOS 自带「快捷指令」即可与电脑互传剪切板。
            </p>

            <strong>📤 发送剪切板到电脑：</strong>
            <ol class="steps">
                <li>添加 <strong>「获取剪贴板」</strong></li>
                <li>添加 <strong>「URL」</strong>：<span class="highlight">http://{primary_ip}:8000/push</span></li>
                <li>添加 <strong>「获取 URL 内容」</strong>：方法选 <b>POST</b>，头部加 <code>Content-Type: application/json</code></li>
                <li>请求体选 <b>JSON</b>，内容：<code>{{"text": "剪贴板"}}</code>（长按"剪贴板"→ 选择「剪贴板」变量）</li>
            </ol>

            <strong style="display:block;margin-top:16px;">📥 从电脑接收剪切板：</strong>
            <ol class="steps">
                <li>添加 <strong>「URL」</strong>：<span class="highlight">http://{primary_ip}:8000/pull</span></li>
                <li>添加 <strong>「获取 URL 内容」</strong>（默认 GET）</li>
                <li>添加 <strong>「获取词典值」</strong>，键填 <code>text</code></li>
                <li>添加 <strong>「拷贝至剪贴板」</strong></li>
            </ol>

            <div class="warn-box">
                <strong>⚠ 注意事项：</strong><br>
                ① iPhone 与电脑必须连接 <strong>同一 Wi-Fi</strong><br>
                ② 首次使用请运行 <code>check_firewall.bat</code>（以管理员身份）放行防火墙<br>
                ③ 详细图文教程请查看 <code>IPHONE_GUIDE.md</code>
            </div>
        </div>

        <div class="footer">
            CrossClip v1.0.0 · 数据仅在局域网内传输 · 隐私安全
        </div>
    </div>

    <script>
        async function refreshClip() {{
            try {{
                const resp = await fetch('/pull');
                const data = await resp.json();
                const preview = document.getElementById('clipPreview');
                if (data.text) {{
                    preview.textContent = data.text;
                }} else {{
                    preview.innerHTML = '<span style="color:#aaa;">剪切板为空</span>';
                }}
            }} catch (e) {{
                document.getElementById('clipPreview').textContent = '加载失败: ' + e;
            }}
        }}

        function copyToClipboard(text) {{
            navigator.clipboard.writeText(text).then(() => {{
                alert('已复制: ' + text);
            }});
        }}

        // 页面加载时自动获取
        refreshClip();
    </script>
</body>
</html>"""
    return HTMLResponse(content=html, status_code=200)


@app.get("/pull", response_model=ClipboardResponse)
async def pull():
    """
    读取 Windows 剪切板内容。
    iPhone 快捷指令：GET 请求此接口，将返回的 text 写入 iOS 剪切板。
    响应头强制 UTF-8 编码以确保中文正确传输。
    """
    try:
        text = pyperclip.paste()
        if text is None:
            text = ""
        # 记录到历史
        if text.strip():
            clip_history.add(text, source="local")
        return JSONResponse(
            content={"text": text, "status": "ok"},
            media_type="application/json; charset=utf-8",
        )
    except pyperclip.PyperclipException as e:
        raise HTTPException(
            status_code=500,
            detail=f"剪切板读取失败（可能处于远程桌面或无 GUI 环境）: {e}",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取剪切板失败: {str(e)}")


@app.post("/push", response_model=ClipboardResponse)
async def push(req: PushRequest):
    """
    将文本写入 Windows 剪切板。
    iPhone 快捷指令：POST 请求此接口，Body 为 {"text": "剪贴板内容"}。
    支持 UTF-8 中文内容。
    """
    if not req.text:
        raise HTTPException(status_code=400, detail="text 字段不能为空")

    try:
        pyperclip.copy(req.text)
        # 验证写入
        written = pyperclip.paste()
        clip_history.add(req.text, source="iphone")
        return JSONResponse(
            content={"text": written, "status": "ok"},
            media_type="application/json; charset=utf-8",
        )
    except pyperclip.PyperclipException as e:
        raise HTTPException(
            status_code=500,
            detail=f"剪切板写入失败（可能处于远程桌面或无 GUI 环境）: {e}",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"写入剪切板失败: {str(e)}")


@app.get("/history")
async def history(limit: int = Query(default=20, ge=1, le=50)):
    """
    获取剪切板历史记录（最近 N 条，最多 50 条）。
    用于查看过往的剪切板内容。
    """
    items = clip_history.get_all(limit)
    return JSONResponse(
        content={
            "status": "ok",
            "count": len(items),
            "items": items,
        },
        media_type="application/json; charset=utf-8",
    )


@app.delete("/history")
async def clear_history():
    """清空剪切板历史记录"""
    clip_history.clear()
    return {"status": "ok", "message": "历史记录已清空"}


@app.get("/status")
async def status():
    """健康检查 + 网络信息"""
    return JSONResponse(
        content={
            "status": "running",
            "hostname": socket.gethostname(),
            "local_ip": get_local_ip(),
            "all_ips": get_all_local_ips(),
            "history_count": len(clip_history),
        },
        media_type="application/json; charset=utf-8",
    )


# ── 工具函数 ──────────────────────────────────────────────────
def get_local_ip() -> str:
    """获取本机局域网 IPv4 地址"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(1)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def get_all_local_ips() -> list[str]:
    """获取本机所有 IPv4 地址（多网卡场景）"""
    ips = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith("127."):
                ips.append(ip)
    except Exception:
        pass
    return ips if ips else ["127.0.0.1"]


def print_startup_banner():
    """打印启动信息"""
    ips = get_all_local_ips()
    primary_ip = ips[0] if ips else "127.0.0.1"

    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║        CrossClip - 跨平台剪切板同步工具         ║")
    print("╠══════════════════════════════════════════════════╣")
    print(f"║  服务地址: http://{primary_ip}:8000")
    if len(ips) > 1:
        for ip in ips[1:]:
            print(f"║            http://{ip}:8000")
    print(f"║  本地地址: http://localhost:8000")
    print(f"║  仪表盘:   http://localhost:8000")
    print(f"║  API 文档: http://localhost:8000/docs")
    print("╠══════════════════════════════════════════════════╣")
    print("║  iPhone 快捷指令配置:                            ║")
    print(f"║  📤 发送: POST http://{primary_ip}:8000/push     ║")
    print(f"║  📥 接收: GET  http://{primary_ip}:8000/pull     ║")
    print("╠══════════════════════════════════════════════════╣")
    print("║  ⚠ 注意事项:                                     ║")
    print("║  1. iPhone 与电脑必须在同一 Wi-Fi 网络           ║")
    print("║  2. 首次运行请以管理员身份运行 check_firewall.bat║")
    print("║  3. 浏览器打开仪表盘页面获取完整配置指南         ║")
    print("╚══════════════════════════════════════════════════╝")
    print()


# ── 入口 ──────────────────────────────────────────────────────
def run_server(host: str = "0.0.0.0", port: int = 8000, quiet: bool = False):
    """启动 Uvicorn 服务器（供 main.py 和 tray_app.py 调用）"""
    if not quiet:
        print_startup_banner()
    uvicorn.run(app, host=host, port=port, log_level="info" if not quiet else "warning")


if __name__ == "__main__":
    run_server()
