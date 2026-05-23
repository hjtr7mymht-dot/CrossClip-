# -*- mode: python ; coding: utf-8 -*-
"""
CrossClip PyInstaller 打包配置
==============================
打包为单个 EXE 文件，双击即运行 GUI 界面。
"""

import sys
from pathlib import Path

# ── 基础配置 ──────────────────────────────────────────────────

app_name = "CrossClip"
entry_script = "gui_launcher.pyw"
icon_file = None  # 使用代码生成的图标，无需外部 ico

# ── 隐式导入 ──────────────────────────────────────────────────
# PyInstaller 可能检测不到的模块
hidden_imports = [
    # Uvicorn 依赖
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    # FastAPI 依赖
    "fastapi",
    "fastapi.middleware",
    "fastapi.middleware.cors",
    "fastapi.responses",
    "starlette",
    "pydantic",
    # 项目模块
    "main",
    "tray_app",
    "crossclip_launcher",
    # 标准库
    "socket",
    "threading",
    "json",
    "ctypes",
    "argparse",
    "subprocess",
    "pyperclip",
    # PIL (托盘图标)
    "PIL",
    "PIL.Image",
    "PIL.ImageDraw",
]

# ── 排除模块（减小体积） ─────────────────────────────────────
excluded_modules = [
    "tkinter.test",
    "lib2to3",
    "distutils",
    "setuptools",
    "pip",
    "wheel",
    "pkg_resources",
    "test",
    "unittest",
]

# ── PyInstaller Analysis ─────────────────────────────────────

a = Analysis(
    [entry_script],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excluded_modules,
    noarchive=False,
)

pyz = PYZ(a.pure)

# ── EXE ─────────────────────────────────────────────────────

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=app_name,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # 无命令行窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,
)
