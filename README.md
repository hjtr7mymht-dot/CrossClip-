# CrossClip — 跨平台剪切板同步工具

> 零成本 · 轻量级 · 隐私安全 — Windows ↔ iPhone 局域网剪切板文本互传

---

## 📋 项目概述

CrossClip 让 Windows 和 iPhone 在**同一局域网**内实时同步剪切板文本内容。

- **Windows 端**：Python 后台服务（FastAPI），支持托盘运行、开机自启、Web 仪表盘
- **iPhone 端**：无需安装 App，仅用系统自带「**快捷指令 (Shortcuts)**」即可
- **传输方式**：纯局域网 HTTP，数据不经过任何云端服务器
- **附加功能**：精美桌面 GUI、剪切板历史记录、一键防火墙配置、API 文档自动生成

---

## 🚀 快速开始（Windows）

### 1. 安装 Python 依赖（仅需一次）

```bash
# 推荐：创建虚拟环境
python -m venv .venv
.venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 一键启动 ✨

> 🎯 **双击 `启动CrossClip.vbs`** — 漂亮的 GUI 界面弹出，点击「一键启动」即可。  
> 全程无命令行窗口！

| 入口 | 效果 |
|------|------|
| 🌟 **`启动CrossClip.vbs`** | 精美 GUI 界面，状态面板 + IP 显示 + 剪切板预览 |
| 👻 `start_hidden.vbs` | 纯后台托盘模式，无任何窗口 |

> 🎉 **GUI 启动器自动完成：**
> 1. 终止旧进程（如有）
> 2. 检测并配置 Windows 防火墙
> 3. 启动 CrossClip 服务
> 4. 显示服务状态 + 局域网地址（可一键复制）

首次运行时若弹出 **UAC 窗口**，点击「**是**」允许防火墙配置即可。

### 3. 打开仪表盘

服务启动后浏览器会自动打开 `http://localhost:8000`，也可手动访问。页面提供：
- 🟢 服务运行状态
- 🌐 局域网 IP 地址（一键复制，配置 iPhone 用）
- 📋 当前剪切板内容预览
- 📡 API 接口说明
- 📱 iPhone 快捷指令配置步骤

### 4. 设置开机自启（可选）

右键 `install_autostart.bat` → **以管理员身份运行**。

取消自启：
```bash
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v CrossClip /f
```

---

## 📱 iPhone 快捷指令配置

> 📖 **详细图文教程请查看：[IPHONE_GUIDE.md](./IPHONE_GUIDE.md)**

### 快速参考

| 指令 | 核心操作 |
|------|----------|
| 📤 **发送到电脑** | 获取剪贴板 → POST `http://你的IP:8000/push` (JSON `{"text":"..."}`) |
| 📥 **从电脑接收** | GET `http://你的IP:8000/pull` → 获取词典值 `text` → 拷贝至剪贴板 |

### iOS 自动化

- **打开微信时自动发送**：快捷指令 → 自动化 → App → 微信 →「已打开」→ 运行发送指令
- **桌面小组件**：添加「快捷指令」小组件到主屏幕

---

## 🔧 API 接口文档

启动服务后访问 `http://localhost:8000/docs` 查看交互式 Swagger 文档。

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/` | 🌐 **仪表盘首页**（HTML 页面，含状态/配置/剪切板预览） |
| `GET` | `/pull` | 📋 读取 Windows 剪切板 → `{"text":"...", "status":"ok"}` |
| `POST` | `/push` | ✏️ 写入 Windows 剪切板 ← `{"text":"..."}` |
| `GET` | `/status` | 🩺 健康检查 + 网络信息 |
| `GET` | `/history` | 📜 剪切板历史记录（`?limit=20`） |
| `DELETE` | `/history` | 🗑 清空历史记录 |
| `GET` | `/docs` | 📖 Swagger API 交互文档 |

---

## 🔥 防火墙配置

**最简单的方法**：以管理员身份运行 `check_firewall.bat`，自动完成所有配置。

**手动方法**（管理员 PowerShell）：

```powershell
New-NetFirewallRule -DisplayName "CrossClip (Port 8000)" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private,Public
```

---

## 📁 项目结构

```
CrossClip/
├── 启动CrossClip.vbs       # 🌟 一键启动（双击 → 精美 GUI）
├── gui_launcher.pyw        # 🎨 桌面 GUI 启动器（现代化界面）
├── crossclip_launcher.py   # 命令行启动器（备用）
├── main.py                 # 核心服务器（FastAPI + 剪切板 + 仪表盘）
├── tray_app.py             # 系统托盘程序（后台静默运行）
├── requirements.txt        # Python 依赖清单
├── start.bat               # 控制台启动（备用）
├── start_hidden.vbs        # 隐藏窗口启动（托盘模式）
├── check_firewall.bat      # 防火墙手动配置脚本（备用）
├── install_autostart.bat   # 开机自启注册脚本
├── IPHONE_GUIDE.md         # 📱 iPhone 快捷指令配置指南（小白版）
└── README.md               # 本文件
```

---

## 🛠 技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| 运行环境 | Python 3.9+ | 跨平台脚本语言 |
| Web 框架 | FastAPI | 高性能异步 RESTful API |
| ASGI 服务器 | Uvicorn | 轻量级 Python 服务器 |
| 剪切板 | Pyperclip | 跨平台剪切板读写库 |
| 系统托盘 | Pystray + Pillow | Windows 通知区域图标 |
| iPhone 端 | iOS 快捷指令 | 系统原生，无需安装 App |

---

## 📐 架构图

```
┌─────────────────────┐         HTTP (LAN)        ┌─────────────────────┐
│     Windows PC      │ ◄────────────────────────► │      iPhone         │
│                     │                            │                     │
│  ┌───────────────┐  │   POST /push {text:"Hi"}   │  ┌───────────────┐  │
│  │  CrossClip    │  │ ◄───────────────────────── │  │ 快捷指令:发送  │  │
│  │  FastAPI:8000 │  │                            │  └───────────────┘  │
│  │               │  │   GET /pull → {"text":"Hi"} │  ┌───────────────┐  │
│  │  pyperclip ◄──┼──┼ ─────────────────────────► │  │ 快捷指令:接收  │  │
│  │  (剪切板)     │  │                            │  └───────────────┘  │
│  └───────────────┘  │                            │                     │
└─────────────────────┘                            └─────────────────────┘
```

---

## ⚠ 已知限制

1. 仅支持**纯文本**同步（不支持图片/文件/富文本）
2. 依赖局域网，**不支持蜂窝数据**远程访问
3. 远程桌面 / 无 GUI 会话环境下 pyperclip 可能无法读写剪切板
4. iPhone 快捷指令需要 iOS 12+
5. 电脑 IP 变化后需更新快捷指令中的 URL

---

## 📄 License

MIT — 自由使用、修改、分发。
<img width="1206" height="2622" alt="ff45daf6a327967be2a703ceed2b4524" src="https://github.com/user-attachments/assets/7572fbdb-e84e-407b-adf0-2dc68d60bbf5" />
