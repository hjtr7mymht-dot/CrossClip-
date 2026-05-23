@echo off
chcp 65001 >nul
title CrossClip - 开机自启安装

cd /d "%~dp0"

echo.
echo ╔══════════════════════════════════════════════╗
echo ║   CrossClip - 开机自启设置                  ║
echo ╚══════════════════════════════════════════════╝
echo.

:: 获取当前完整路径
set "SCRIPT_DIR=%~dp0"
set "VBS_PATH=%SCRIPT_DIR%start_hidden.vbs"

echo 当前目录: %SCRIPT_DIR%
echo 启动脚本: %VBS_PATH%
echo.

:: 写入注册表 HKCU\Software\Microsoft\Windows\CurrentVersion\Run
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" ^
    /v "CrossClip" ^
    /t REG_SZ ^
    /d "wscript.exe \"%VBS_PATH%\"" ^
    /f

if %ERRORLEVEL% EQU 0 (
    echo ✅ 开机自启设置成功！
    echo.
    echo CrossClip 将在下次开机时自动以托盘模式启动。
    echo 如需取消，运行:  reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v CrossClip /f
) else (
    echo ❌ 设置失败，请以管理员身份运行此脚本。
)

echo.
pause
