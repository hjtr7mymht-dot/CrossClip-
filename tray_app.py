"""
CrossClip 系统托盘程序
======================
以托盘图标形式在后台运行，不显示控制台窗口。
启动方式: pythonw tray_app.py
"""

import threading
import webbrowser
import sys
import os

# 将 main.py 所在目录加入搜索路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pystray
from PIL import Image, ImageDraw
from main import run_server, get_all_local_ips, get_local_ip


# ── 生成托盘图标 ──────────────────────────────────────────────
def create_icon_image(size: int = 64) -> Image.Image:
    """用 Pillow 生成一个剪切板图标（无需外部 .ico 文件）"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 背景圆角矩形
    margin = 4
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=size // 6,
        fill=(66, 133, 244),  # Google Blue
    )

    # 剪切板图标（简化版）
    # 顶部夹子
    clip_top = size * 0.25
    clip_bottom = size * 0.42
    clip_left = size * 0.35
    clip_right = size * 0.65
    draw.rectangle(
        [clip_left, clip_top, clip_right, clip_bottom],
        fill=(255, 255, 255),
    )
    # 夹子中间的椭圆
    draw.ellipse(
        [clip_left + 2, clip_top - 3, clip_right - 2, clip_bottom + 3],
        fill=(66, 133, 244),
    )

    # 底部面板
    panel_top = size * 0.48
    panel_bottom = size * 0.85
    panel_left = size * 0.18
    panel_right = size * 0.82
    draw.rounded_rectangle(
        [panel_left, panel_top, panel_right, panel_bottom],
        radius=size // 12,
        fill=(255, 255, 255),
    )

    # 面板上的文字行
    line_y1 = panel_top + (panel_bottom - panel_top) * 0.35
    line_y2 = panel_top + (panel_bottom - panel_top) * 0.58
    line_y3 = panel_top + (panel_bottom - panel_top) * 0.81
    line_color = (180, 180, 180)
    line_h = max(1, size // 24)

    for ly in [line_y1, line_y2]:
        draw.rounded_rectangle(
            [panel_left + size * 0.12, ly, panel_right - size * 0.12, ly + line_h],
            radius=line_h // 2,
            fill=line_color,
        )
    # 最后一行短一点
    draw.rounded_rectangle(
        [panel_left + size * 0.18, line_y3, panel_right - size * 0.35, line_y3 + line_h],
        radius=line_h // 2,
        fill=line_color,
    )

    return img


# ── 菜单回调 ──────────────────────────────────────────────────
def on_open_dashboard(icon, item):
    """在浏览器中打开仪表盘首页"""
    ip = get_local_ip()
    webbrowser.open(f"http://{ip}:8000")


def on_open_docs(icon, item):
    """在浏览器中打开 API 文档"""
    ip = get_local_ip()
    webbrowser.open(f"http://{ip}:8000/docs")


def on_copy_ip(icon, item):
    """复制服务器地址到剪切板"""
    import pyperclip
    ip = get_local_ip()
    pyperclip.copy(f"http://{ip}:8000")


def on_quit(icon, item):
    """退出程序"""
    icon.stop()
    os._exit(0)


# ── 托盘启动 ──────────────────────────────────────────────────
def setup_tray():
    """创建并运行系统托盘图标"""
    icon_image = create_icon_image()

    menu = pystray.Menu(
        pystray.MenuItem("🏠 打开仪表盘", on_open_dashboard, default=True),
        pystray.MenuItem("📖 API 文档", on_open_docs),
        pystray.MenuItem("📋 复制服务器地址", on_copy_ip),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("❌ 退出", on_quit),
    )

    icon = pystray.Icon(
        "CrossClip",
        icon_image,
        "CrossClip - 剪切板同步",
        menu,
    )

    return icon


def main():
    # 在后台线程启动 FastAPI 服务器
    server_thread = threading.Thread(
        target=run_server,
        kwargs={"host": "0.0.0.0", "port": 8000, "quiet": True},
        daemon=True,
    )
    server_thread.start()

    # 打印启动信息（托盘模式下也输出到控制台，如果可见的话）
    ips = get_all_local_ips()
    primary_ip = ips[0] if ips else "127.0.0.1"
    print("CrossClip 已启动（托盘模式）")
    print(f"  仪表盘: http://{primary_ip}:8000")
    for ip in ips[1:]:
        print(f"          http://{ip}:8000")
    print("  右键托盘图标可操作")
    print("  左键托盘图标打开仪表盘")

    # 启动托盘图标（阻塞主线程）
    icon = setup_tray()
    icon.run()


if __name__ == "__main__":
    main()
