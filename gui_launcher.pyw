"""
CrossClip GUI 启动器
====================
现代化桌面启动器 — 双击即用，无命令行窗口。

功能：
  - 🎨 精美的现代化 UI
  - 🔥 自动检测并配置防火墙
  - 🚀 一键启动/停止服务
  - 🌐 显示局域网 IP（一键复制）
  - 📊 实时状态反馈
  - 📋 剪切板预览
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import subprocess
import socket
import sys
import os
import time
import ctypes
import json

# ── Windows DPI 适配 ─────────────────────────────────────────
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# ── 颜色主题 ──────────────────────────────────────────────────
COLORS = {
    "bg":           "#1a1a2e",   # 深色背景
    "card":         "#16213e",   # 卡片背景
    "accent":       "#0f3460",   # 强调色
    "primary":      "#4285f4",   # 主色调（Google Blue）
    "success":      "#4caf50",   # 成功绿色
    "warning":      "#ff9800",   # 警告橙色
    "danger":       "#f44336",   # 危险红色
    "text":         "#e0e0e0",   # 主文字
    "text_secondary":"#a0a0a0",  # 次要文字
    "text_bright":  "#ffffff",   # 亮色文字
    "border":       "#2a2a4a",   # 边框
    "hover":        "#1e3a5f",   # 悬停
}


# ── 工具函数 ──────────────────────────────────────────────────

def get_local_ip() -> str:
    """获取本机首选局域网 IPv4 地址"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(1)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def get_all_ips() -> list:
    """获取所有非回环 IPv4 地址"""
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


def is_server_running(port: int = 8000) -> bool:
    """检查服务是否在运行"""
    try:
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True, text=True, timeout=3
        )
        for line in result.stdout.splitlines():
            if f":{port}" in line and "LISTENING" in line:
                return True
        return False
    except Exception:
        return False


def kill_old_server(port: int = 8000):
    """终止占用端口的旧 CrossClip 进程"""
    try:
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.splitlines():
            if f":{port}" in line and "LISTENING" in line:
                parts = line.strip().split()
                pid = int(parts[-1])
                proc_result = subprocess.run(
                    ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                    capture_output=True, text=True, timeout=5
                )
                proc_name = proc_result.stdout.strip().split(",")[0].strip('"')
                if "python" in proc_name.lower():
                    subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                                   capture_output=True, timeout=5)
                    time.sleep(1)
    except Exception:
        pass


def add_firewall_rule_silent() -> bool:
    """静默添加防火墙规则"""
    try:
        rule_name = "CrossClip Server (Port 8000)"
        subprocess.run(
            ["netsh", "advfirewall", "firewall", "delete", "rule", f"name={rule_name}"],
            capture_output=True, timeout=5
        )
        result = subprocess.run(
            ["netsh", "advfirewall", "firewall", "add", "rule",
             f"name={rule_name}", "dir=in", "action=allow",
             "protocol=TCP", "localport=8000", "profile=private,public"],
            capture_output=True, text=True, timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False


def is_admin() -> bool:
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


# ═══════════════════════════════════════════════════════════════
#  GUI 主类
# ═══════════════════════════════════════════════════════════════

class CrossClipGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("CrossClip - 跨平台剪切板同步")
        self.root.geometry("520x620")
        self.root.resizable(False, False)
        self.root.configure(bg=COLORS["bg"])

        # 居中显示
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - 520) // 2
        y = (sh - 620) // 2
        self.root.geometry(f"520x620+{x}+{y}")

        # 设置窗口图标（用 emoji 作标题栏标记）
        self.root.iconbitmap(default="")

        # 状态
        self.server_running = False
        self.server_thread = None
        self._check_timer = None

        # 构建 UI
        self._build_ui()

        # 初始状态刷新
        self._refresh_status()

    # ── UI 构建 ───────────────────────────────────────────────

    def _create_card(self, parent, **kwargs) -> tk.Frame:
        """创建一个卡片式 Frame"""
        card = tk.Frame(
            parent,
            bg=COLORS["card"],
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            **kwargs,
        )
        return card

    def _create_button(self, parent, text, command, color=COLORS["primary"],
                       width=12, font_size=11, **kwargs):
        """创建统一样式的按钮"""
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg=COLORS["text_bright"],
            font=("Microsoft YaHei UI", font_size, "bold"),
            relief="flat",
            borderwidth=0,
            padx=16,
            pady=6,
            cursor="hand2",
            activebackground=self._lighten(color),
            activeforeground=COLORS["text_bright"],
            **kwargs,
        )
        # 悬停效果
        btn.bind("<Enter>", lambda e, b=btn, c=self._lighten(color): b.configure(bg=c))
        btn.bind("<Leave>", lambda e, b=btn, c=color: b.configure(bg=c))
        return btn

    def _lighten(self, hex_color: str) -> str:
        """使颜色变亮"""
        try:
            r = int(hex_color[1:3], 16)
            g = int(hex_color[3:5], 16)
            b = int(hex_color[5:7], 16)
            r = min(255, r + 30)
            g = min(255, g + 30)
            b = min(255, b + 30)
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return hex_color

    def _build_ui(self):
        """构建完整 UI 布局"""

        # ── 顶部标题栏 ──
        header = tk.Frame(self.root, bg=COLORS["accent"], height=90)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="🔗  CrossClip",
            font=("Microsoft YaHei UI", 22, "bold"),
            fg=COLORS["text_bright"],
            bg=COLORS["accent"],
        ).pack(pady=(16, 0))

        tk.Label(
            header,
            text="跨平台剪切板同步 · Windows ↔ iPhone",
            font=("Microsoft YaHei UI", 10),
            fg=COLORS["text_secondary"],
            bg=COLORS["accent"],
        ).pack()

        # ── 主内容区域（可滚动） ──
        main = tk.Frame(self.root, bg=COLORS["bg"])
        main.pack(fill="both", expand=True, padx=16, pady=12)

        # ── 状态卡片 ──
        self.status_card = self._create_card(main)
        self.status_card.pack(fill="x", pady=(0, 10))

        status_header = tk.Frame(self.status_card, bg=COLORS["card"])
        status_header.pack(fill="x", padx=14, pady=(12, 6))

        self.status_dot = tk.Canvas(
            status_header, width=12, height=12,
            bg=COLORS["card"], highlightthickness=0
        )
        self.status_dot.pack(side="left", padx=(0, 8))
        self._dot = self.status_dot.create_oval(1, 1, 11, 11, fill=COLORS["danger"], outline="")

        self.status_label = tk.Label(
            status_header,
            text="● 服务未启动",
            font=("Microsoft YaHei UI", 12, "bold"),
            fg=COLORS["text_secondary"],
            bg=COLORS["card"],
        )
        self.status_label.pack(side="left")

        # 启动/停止按钮
        self.btn_frame = tk.Frame(self.status_card, bg=COLORS["card"])
        self.btn_frame.pack(pady=(4, 12))

        self.start_btn = self._create_button(
            self.btn_frame, "▶  一键启动", self._on_start,
            color=COLORS["primary"], width=14
        )
        self.start_btn.pack(side="left", padx=4)

        self.stop_btn = self._create_button(
            self.btn_frame, "■  停止服务", self._on_stop,
            color=COLORS["danger"], width=14
        )

        self.dashboard_btn = self._create_button(
            self.btn_frame, "🌐 仪表盘", self._open_dashboard,
            color=COLORS["success"], width=12
        )

        # ── IP 地址卡片 ──
        self.ip_card = self._create_card(main)
        self.ip_card.pack(fill="x", pady=(0, 10))

        tk.Label(
            self.ip_card,
            text="🌐  局域网地址",
            font=("Microsoft YaHei UI", 11, "bold"),
            fg=COLORS["text"],
            bg=COLORS["card"],
        ).pack(anchor="w", padx=14, pady=(12, 8))

        self.ip_container = tk.Frame(self.ip_card, bg=COLORS["card"])
        self.ip_container.pack(fill="x", padx=14, pady=(0, 12))

        # ── 剪切板预览卡片 ──
        self.clip_card = self._create_card(main)
        self.clip_card.pack(fill="x", pady=(0, 10))

        clip_header = tk.Frame(self.clip_card, bg=COLORS["card"])
        clip_header.pack(fill="x", padx=14, pady=(12, 4))

        tk.Label(
            clip_header,
            text="📋  当前剪切板",
            font=("Microsoft YaHei UI", 11, "bold"),
            fg=COLORS["text"],
            bg=COLORS["card"],
        ).pack(side="left")

        self.refresh_btn = tk.Button(
            clip_header,
            text="🔄 刷新",
            command=self._refresh_clipboard,
            bg=COLORS["accent"],
            fg=COLORS["text_secondary"],
            font=("Microsoft YaHei UI", 9),
            relief="flat",
            borderwidth=0,
            padx=8,
            pady=2,
            cursor="hand2",
            activebackground=COLORS["hover"],
            activeforeground=COLORS["text"],
        )
        self.refresh_btn.pack(side="right")

        self.clip_text = tk.Text(
            self.clip_card,
            height=4,
            bg=COLORS["bg"],
            fg=COLORS["text"],
            font=("Microsoft YaHei UI", 10),
            relief="flat",
            borderwidth=0,
            padx=10,
            pady=8,
            wrap="word",
            state="disabled",
        )
        self.clip_text.pack(fill="x", padx=14, pady=(0, 12))

        # ── 底部信息 ──
        footer = tk.Frame(self.root, bg=COLORS["bg"], height=36)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)

        tk.Label(
            footer,
            text="v1.0.0  ·  数据仅在局域网内传输  ·  隐私安全",
            font=("Microsoft YaHei UI", 8),
            fg=COLORS["text_secondary"],
            bg=COLORS["bg"],
        ).pack(pady=8)

        # ── 初始刷新 IP 列表 ──
        self._refresh_ip_list()
        self._refresh_clipboard()

    # ── IP 地址列表 ───────────────────────────────────────────

    def _refresh_ip_list(self):
        """刷新 IP 地址列表"""
        for widget in self.ip_container.winfo_children():
            widget.destroy()

        ips = get_all_ips()
        if not ips:
            tk.Label(
                self.ip_container,
                text="未检测到网络连接",
                font=("Microsoft YaHei UI", 10),
                fg=COLORS["text_secondary"],
                bg=COLORS["card"],
            ).pack(anchor="w")
            return

        for ip in ips:
            row = tk.Frame(self.ip_container, bg=COLORS["card"])
            row.pack(fill="x", pady=2)

            url = f"http://{ip}:8000"

            # IP 地址显示
            ip_label = tk.Label(
                row,
                text=url,
                font=("Consolas", 11),
                fg=COLORS["primary"],
                bg=COLORS["card"],
                cursor="hand2",
            )
            ip_label.pack(side="left")
            ip_label.bind("<Button-1>", lambda e, u=url: self._copy_to_clipboard(u))

            # 复制按钮
            copy_btn = tk.Button(
                row,
                text="📋",
                command=lambda u=url: self._copy_to_clipboard(u),
                bg=COLORS["accent"],
                fg=COLORS["text"],
                font=("Segoe UI", 9),
                relief="flat",
                borderwidth=0,
                padx=6,
                pady=1,
                cursor="hand2",
                activebackground=COLORS["hover"],
            )
            copy_btn.pack(side="right")

            # 网卡名标签
            if "192.168" in ip or ip.startswith("10."):
                tag = "🏠  家庭网络"
            elif ip.startswith("172."):
                tag = "🔧  虚拟网卡"
            else:
                tag = "🔌  其他"

            tk.Label(
                row,
                text=tag,
                font=("Microsoft YaHei UI", 8),
                fg=COLORS["text_secondary"],
                bg=COLORS["card"],
            ).pack(side="right", padx=8)

    # ── 剪切板 ────────────────────────────────────────────────

    def _refresh_clipboard(self):
        """刷新剪切板预览"""
        try:
            import pyperclip
            text = pyperclip.paste()
        except Exception:
            text = "（无法读取剪切板）"

        self.clip_text.configure(state="normal")
        self.clip_text.delete("1.0", "end")
        if text:
            # 截断过长内容
            display = text[:500] + ("..." if len(text) > 500 else "")
            self.clip_text.insert("1.0", display)
        else:
            self.clip_text.insert("1.0", "剪切板为空")
            self.clip_text.tag_add("empty", "1.0", "end")
            self.clip_text.tag_config("empty", foreground=COLORS["text_secondary"])
        self.clip_text.configure(state="disabled")

    # ── 状态刷新 ──────────────────────────────────────────────

    def _refresh_status(self):
        """刷新服务运行状态"""
        running = is_server_running()
        self.server_running = running

        if running:
            self.status_dot.itemconfig(self._dot, fill=COLORS["success"])
            self.status_label.configure(
                text="●  服务运行中",
                fg=COLORS["success"],
            )
            self.start_btn.pack_forget()
            self.stop_btn.pack(side="left", padx=4)
            self.dashboard_btn.pack(side="left", padx=4)
        else:
            self.status_dot.itemconfig(self._dot, fill=COLORS["danger"])
            self.status_label.configure(
                text="●  服务未启动",
                fg=COLORS["text_secondary"],
            )
            self.stop_btn.pack_forget()
            self.dashboard_btn.pack_forget()
            self.start_btn.pack(side="left", padx=4)

        # 定时检查
        if self._check_timer:
            self.root.after_cancel(self._check_timer)
        self._check_timer = self.root.after(3000, self._refresh_status)

    # ── 操作 ──────────────────────────────────────────────────

    def _on_start(self):
        """一键启动"""
        self.start_btn.configure(text="⏳ 启动中...", state="disabled")

        def startup():
            # 1. 终止旧进程
            if is_server_running():
                self._log_to_status("正在终止旧进程...")
                kill_old_server()
                time.sleep(1)

            # 2. 防火墙
            self._log_to_status("检测防火墙...")
            has_admin = is_admin()
            if has_admin:
                ok = add_firewall_rule_silent()
                if ok:
                    self._log_to_status("防火墙规则已添加")
                else:
                    self._log_to_status("防火墙配置失败，手机可能无法访问")
            else:
                # 非管理员，静默尝试
                try:
                    add_firewall_rule_silent()
                except Exception:
                    pass
                self._log_to_status("非管理员模式（如手机超时请手动放行防火墙）")

            # 3. 启动服务器
            self._log_to_status("正在启动服务...")

            script_dir = os.path.dirname(os.path.abspath(__file__))
            sys.path.insert(0, script_dir)

            try:
                from main import run_server
                self.server_thread = threading.Thread(
                    target=run_server,
                    kwargs={"host": "0.0.0.0", "port": 8000, "quiet": True},
                    daemon=True,
                )
                self.server_thread.start()
                time.sleep(2)

                if is_server_running():
                    self._log_to_status("")
                    self.root.after(0, self._on_start_success)
                else:
                    self._log_to_status("启动异常，请检查日志")
                    self.root.after(0, self._on_start_failed)
            except Exception as e:
                self._log_to_status(f"启动失败: {e}")
                self.root.after(0, self._on_start_failed)

        threading.Thread(target=startup, daemon=True).start()

    def _on_start_success(self):
        """启动成功"""
        self._refresh_status()
        self._refresh_ip_list()
        self.start_btn.configure(text="▶  一键启动", state="normal")

    def _on_start_failed(self):
        """启动失败"""
        self.start_btn.configure(text="▶  重试", state="normal")
        self._refresh_status()

    def _on_stop(self):
        """停止服务"""
        self.stop_btn.configure(text="⏳ 停止中...", state="disabled")
        kill_old_server()
        time.sleep(0.5)
        self.server_running = False
        self.stop_btn.configure(text="■  停止服务", state="normal")
        self._refresh_status()

    def _open_dashboard(self):
        """打开仪表盘"""
        ip = get_local_ip()
        url = f"http://{ip}:8000"
        os.startfile(url)

    def _copy_to_clipboard(self, text: str):
        """复制到剪切板"""
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        # 视觉反馈：短暂显示提示
        self._show_toast(f"已复制 ✓")

    def _show_toast(self, message: str):
        """显示底部提示"""
        toast = tk.Label(
            self.root,
            text=message,
            font=("Microsoft YaHei UI", 10, "bold"),
            fg=COLORS["text_bright"],
            bg=COLORS["success"],
            padx=20,
            pady=4,
        )
        toast.place(relx=0.5, rely=0.95, anchor="s")
        self.root.after(1500, toast.destroy)

    def _log_to_status(self, message: str):
        """在状态标签显示日志（线程安全）"""
        if message:
            self.root.after(0, lambda: self.status_label.configure(
                text=f"⏳  {message}",
                fg=COLORS["warning"],
            ))
        # 更新状态圆点为闪烁效果
        if message:
            self.root.after(0, lambda: self.status_dot.itemconfig(
                self._dot, fill=COLORS["warning"]
            ))

    # ── 主循环 ────────────────────────────────────────────────

    def run(self):
        # 窗口关闭时停止定时器
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        if self._check_timer:
            self.root.after_cancel(self._check_timer)
        self.root.destroy()


# ═══════════════════════════════════════════════════════════════
#  入口
# ═══════════════════════════════════════════════════════════════

def main():
    app = CrossClipGUI()
    app.run()


if __name__ == "__main__":
    main()
