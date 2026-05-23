@echo off
chcp 65001 >nul
title CrossClip - 防火墙检测与放行

cd /d "%~dp0"

echo.
echo ╔══════════════════════════════════════════════╗
echo ║   CrossClip - 防火墙检测与配置             ║
echo ╚══════════════════════════════════════════════╝
echo.

:: ── 检测管理员权限 ──────────────────────────────────────────
net session >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [⚠] 需要管理员权限才能配置防火墙。
    echo.
    echo 请右键此文件 → 「以管理员身份运行」
    echo.
    echo ─────────────────────────────────────────
    echo 或者手动操作：
    echo   1. 打开 Windows 设置 → 隐私和安全性 → Windows 安全中心
    echo   2. 防火墙和网络保护 → 允许应用通过防火墙
    echo   3. 点击「更改设置」→ 「允许其他应用」
    echo   4. 浏览找到 python.exe 或 pythonw.exe 添加
    echo.
    pause
    exit /b 1
)

echo [✓] 已获取管理员权限
echo.

:: ── 检测 Python 路径 ─────────────────────────────────────────
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_PATH=%CD%\.venv\Scripts\python.exe"
    echo [i] 使用虚拟环境 Python: .venv\Scripts\python.exe
) else (
    :: 尝试查找系统 Python
    for /f "tokens=*" %%i in ('where python 2^>nul') do (
        set "PYTHON_PATH=%%i"
        goto :found_python
    )
    :found_python
    if not defined PYTHON_PATH (
        for /f "tokens=*" %%i in ('where python3 2^>nul') do (
            set "PYTHON_PATH=%%i"
        )
    )
    if defined PYTHON_PATH (
        echo [i] 使用系统 Python: %PYTHON_PATH%
    ) else (
        echo [✗] 未找到 Python，请先安装 Python 3.9+
        pause
        exit /b 1
    )
)

echo.

:: ── 检测 CrossClip 端口状态 ──────────────────────────────────
echo [*] 检测端口 8000 监听状态...
netstat -ano | findstr ":8000" | findstr "LISTENING" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [✓] 端口 8000 正在监听
) else (
    echo [i] 端口 8000 当前未在监听（服务可能未启动）
)

echo.

:: ── 放行防火墙入站规则 ───────────────────────────────────────
set "RULE_NAME=CrossClip Server (Port 8000)"

echo [*] 检查防火墙规则...

netsh advfirewall firewall show rule name="%RULE_NAME%" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [i] 防火墙规则已存在，正在更新...
    netsh advfirewall firewall delete rule name="%RULE_NAME%" >nul 2>&1
)

echo [*] 添加入站规则...
netsh advfirewall firewall add rule ^
    name="%RULE_NAME%" ^
    dir=in ^
    action=allow ^
    protocol=TCP ^
    localport=8000 ^
    profile=private,public ^
    description="CrossClip 跨平台剪切板同步工具 - 局域网 HTTP 服务"

if %ERRORLEVEL% EQU 0 (
    echo [✓] 入站规则添加成功！
) else (
    echo [✗] 入站规则添加失败，请尝试手动配置。
)

echo.

:: ── 也放行 Python 程序本身 ───────────────────────────────────
set "APP_RULE_NAME=CrossClip Python"

netsh advfirewall firewall show rule name="%APP_RULE_NAME%" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    netsh advfirewall firewall delete rule name="%APP_RULE_NAME%" >nul 2>&1
)

netsh advfirewall firewall add rule ^
    name="%APP_RULE_NAME%" ^
    dir=in ^
    action=allow ^
    program="%PYTHON_PATH%" ^
    profile=private,public ^
    description="CrossClip Python 进程防火墙放行"

if %ERRORLEVEL% EQU 0 (
    echo [✓] Python 程序规则添加成功！
) else (
    echo [i] Python 程序规则跳过（不影响使用）
)

echo.

:: ── 显示所有相关规则 ─────────────────────────────────────────
echo ═══════════════════════════════════════════════
echo  当前 CrossClip 相关防火墙规则：
echo ═══════════════════════════════════════════════
netsh advfirewall firewall show rule name="%RULE_NAME%" verbose | findstr /i "name enabled direction action protocol localport"

echo.
echo ═══════════════════════════════════════════════
echo  ✅ 防火墙配置完成！
echo.
echo  现在 iPhone 应该可以访问电脑的 CrossClip 服务了。
echo  服务地址示例: http://你的局域网IP:8000
echo.
echo  如果仍然无法连接，请检查：
echo   1. iPhone 和电脑是否在同一 Wi-Fi 下
echo   2. 路由器是否开启了 AP 隔离（需关闭）
echo   3. 是否有第三方防火墙软件（如 360、火绒等）
echo ═══════════════════════════════════════════════
echo.

pause
