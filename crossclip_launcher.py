"""
CrossClip 一键启动器
====================
自动完成防火墙放行 + 服务启动，无需手动操作。

用法:
    python crossclip_launcher.py            # 控制台模式（显示日志）
    python crossclip_launcher.py --tray     # 托盘模式（后台运行）
    python crossclip_launcher.py --firewall-only  # 仅配置防火墙

双击运行即可，程序会自动：
  1. 检测防火墙状态 → 如未放行则自动请求管理员权限添加
  2. 启动 CrossClip 服务
  3. 打开浏览器显示仪表盘
"""

import subprocess
import sys
import os
import time
import ctypes
import socket
import argparse


# ── 工具函数 ──────────────────────────────────────────────────

def is_admin() -> bool:
    """检查当前是否以管理员权限运行"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def run_as_admin(script_path: str, args: list[str] = None) -> bool:
    """以管理员权限重新运行自身"""
    try:
        params = f'"{sys.executable}" "{script_path}"'
        if args:
            params += " " + " ".join(args)
        ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            sys.executable,
            params,
            None,
            1,  # SW_SHOWNORMAL
        )
        return True
    except Exception as e:
        print(f"[✗] 无法获取管理员权限: {e}")
        return False


def firewall_rule_exists(rule_name: str = "CrossClip Server (Port 8000)") -> bool:
    """检查防火墙规则是否存在"""
    try:
        result = subprocess.run(
            ["netsh", "advfirewall", "firewall", "show", "rule", f"name={rule_name}"],
            capture_output=True, text=True, timeout=5
        )
        return "规则数目: 1" in result.stdout or "Rule Count: 1" in result.stdout
    except Exception:
        return False


def add_firewall_rule() -> bool:
    """添加防火墙入站规则（放行端口 8000）"""
    rule_name = "CrossClip Server (Port 8000)"
    try:
        # 先删除旧规则（如果存在）
        subprocess.run(
            ["netsh", "advfirewall", "firewall", "delete", "rule", f"name={rule_name}"],
            capture_output=True, timeout=5
        )

        # 添加新规则
        result = subprocess.run(
            [
                "netsh", "advfirewall", "firewall", "add", "rule",
                f"name={rule_name}",
                "dir=in",
                "action=allow",
                "protocol=TCP",
                "localport=8000",
                "profile=private,public",
                "description=CrossClip 跨平台剪切板同步工具",
            ],
            capture_output=True, text=True, timeout=10
        )

        if result.returncode == 0:
            print("[✓] 防火墙规则已添加（端口 8000 已放行）")
            return True
        else:
            print(f"[✗] 防火墙规则添加失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"[✗] 防火墙配置异常: {e}")
        return False


def ensure_firewall() -> bool:
    """
    确保防火墙已放行。流程：
    1. 检测规则是否存在 → 存在则跳过
    2. 检测是否有管理员权限 → 有则直接添加
    3. 无管理员权限 → 请求提权后重试
    """
    if firewall_rule_exists():
        print("[✓] 防火墙规则已存在，无需配置")
        return True

    print("[!] 防火墙规则不存在，需要配置...")

    if is_admin():
        print("[*] 已有管理员权限，正在添加规则...")
        return add_firewall_rule()
    else:
        print("[*] 需要管理员权限，正在请求提权...")
        print("    请在弹出的 UAC 窗口中点击「是」")
        time.sleep(0.5)

        if run_as_admin(__file__, ["--firewall-only"]):
            print("[*] 已请求提权，等待防火墙配置完成...")
            # 等待防火墙配置完成
            for i in range(15):
                time.sleep(1)
                if firewall_rule_exists():
                    print("[✓] 防火墙配置成功！")
                    return True
                if i % 3 == 0:
                    print(f"    等待中... ({i+1}/15)")
            print("[✗] 防火墙配置超时，请手动运行 check_firewall.bat")
            return False
        else:
            print("[✗] 无法获取管理员权限")
            print("    请右键 check_firewall.bat → 以管理员身份运行")
            return False


def get_primary_ip() -> str:
    """获取本机首选局域网 IP"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(1)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def open_dashboard():
    """在默认浏览器中打开仪表盘"""
    ip = get_primary_ip()
    url = f"http://{ip}:8000"
    try:
        print(f"[*] 正在打开仪表盘: {url}")
        os.startfile(url)
    except Exception:
        print(f"[*] 请手动打开浏览器访问: {url}")


def resolve_port_conflict(port: int = 8000) -> bool:
    """
    检测端口是否被占用，如果是旧 CrossClip 进程则自动终止。
    返回 True 表示端口已释放（或本来就没占用）。
    """
    try:
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.splitlines():
            if f":{port}" in line and "LISTENING" in line:
                parts = line.strip().split()
                pid = int(parts[-1])

                # 获取进程名
                try:
                    proc_result = subprocess.run(
                        ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                        capture_output=True, text=True, timeout=5
                    )
                    proc_name = proc_result.stdout.strip().split(",")[0].strip('"') if proc_result.stdout else ""
                except Exception:
                    proc_name = ""

                # 只自动终止 Python 进程（避免误杀其他程序）
                if "python" in proc_name.lower():
                    print(f"[!] 端口 {port} 被旧 CrossClip 进程占用 (PID: {pid})")
                    print(f"[*] 正在自动终止...")
                    try:
                        subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                                       capture_output=True, timeout=5)
                        time.sleep(1)
                        print(f"[✓] 已终止旧进程，端口已释放")
                        return True
                    except Exception:
                        print(f"[✗] 无法终止进程 PID: {pid}")
                        return False
                else:
                    print(f"[✗] 端口 {port} 被其他程序占用 ({proc_name}, PID: {pid})")
                    print("    请手动关闭该程序或更换端口")
                    return False
        return True  # 端口未被占用
    except Exception as e:
        print(f"[!] 端口检测异常: {e}，跳过")
        return True  # 检测失败时不阻塞启动


def print_banner(mode: str = "控制台"):
    """打印启动横幅"""
    ip = get_primary_ip()
    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║     CrossClip - 跨平台剪切板同步工具            ║")
    print("╠══════════════════════════════════════════════════╣")
    print(f"║  运行模式: {mode:12s}                          ║")
    print(f"║  仪表盘:   http://{ip}:8000".ljust(51) + "║")
    print(f"║  本地访问: http://localhost:8000".ljust(51) + "║")
    print(f"║  API 文档: http://localhost:8000/docs".ljust(51) + "║")
    print("╚══════════════════════════════════════════════════╝")
    print()


# ── 主流程 ────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="CrossClip 一键启动器")
    parser.add_argument("--tray", action="store_true", help="托盘模式（后台运行）")
    parser.add_argument("--firewall-only", action="store_true", help="仅配置防火墙后退出")
    parser.add_argument("--no-browser", action="store_true", help="不自动打开浏览器")
    args = parser.parse_args()

    # ── 仅配置防火墙模式 ──
    if args.firewall_only:
        print("CrossClip 防火墙配置工具")
        if add_firewall_rule():
            print("\n配置完成，可以关闭此窗口。")
        else:
            print("\n配置失败，请检查是否以管理员身份运行。")
        input("\n按回车键退出...")
        return

    # ── 步骤 1：打印横幅 ──
    print_banner("托盘" if args.tray else "控制台")

    # ── 步骤 2：检测并配置防火墙 ──
    print("─" * 50)
    print("[1/3] 检测防火墙状态...")
    firewall_ok = ensure_firewall()
    if not firewall_ok:
        print("\n[!] 防火墙未配置，iPhone 可能无法连接。")
        print("    服务将继续启动，但手机端可能超时。")
        print("    稍后可以手动运行 check_firewall.bat 修复。")
    print()

    # ── 步骤 3：检测端口冲突 ──
    print("─" * 50)
    print("[2/4] 检测端口占用...")
    if not resolve_port_conflict(8000):
        print("\n[✗] 端口 8000 被占用且无法释放，启动失败。")
        print("    请手动关闭占用该端口的程序后重试。")
        input("\n按回车键退出...")
        return
    print()

    # ── 步骤 4：启动服务 ──
    print("─" * 50)
    print("[3/4] 启动 CrossClip 服务...")
    print()

    script_dir = os.path.dirname(os.path.abspath(__file__))

    if args.tray:
        # 托盘模式
        try:
            import threading
            sys.path.insert(0, script_dir)
            from main import run_server
            from tray_app import setup_tray, get_all_local_ips

            # 后台线程启动服务器
            server_thread = threading.Thread(
                target=run_server,
                kwargs={"host": "0.0.0.0", "port": 8000, "quiet": True},
                daemon=True,
            )
            server_thread.start()

            # 等待服务器就绪
            time.sleep(2)

            # 启动托盘
            print("[4/4] 启动系统托盘...")
            print("      CrossClip 已在后台运行，右键托盘图标可操作。")
            icon = setup_tray()
            icon.run()

        except ImportError as e:
            print(f"[✗] 托盘模式需要 pystray 和 Pillow: {e}")
            print("    正在切换到控制台模式...")
            from main import run_server
            run_server()
    else:
        # 控制台模式
        # 短暂延迟后打开浏览器（给服务器启动时间）
        if not args.no_browser:
            def _delayed_open():
                time.sleep(2)
                open_dashboard()
            import threading
            threading.Thread(target=_delayed_open, daemon=True).start()

        from main import run_server
        run_server()


if __name__ == "__main__":
    main()
