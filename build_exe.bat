@echo off
chcp 65001 >nul
title CrossClip - 打包构建

cd /d "%~dp0"

echo.
echo ╔══════════════════════════════════════════════╗
echo ║     CrossClip - EXE 打包工具                ║
echo ╚══════════════════════════════════════════════╝
echo.

:: 选择 Python
if exist ".venv\Scripts\python.exe" (
    set PYTHON=.venv\Scripts\python.exe
) else (
    set PYTHON=python
)

echo [*] 清理旧构建...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

echo [*] 开始打包（约 1-3 分钟）...
echo.

%PYTHON% -m PyInstaller crossclip.spec --clean --noconfirm

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ╔══════════════════════════════════════════════╗
    echo ║  ✅ 打包成功！                              ║
    echo ╠══════════════════════════════════════════════╣
    echo ║  EXE 位置: dist\CrossClip.exe               ║
    echo ║  双击即可运行，无需安装 Python！            ║
    echo ╚══════════════════════════════════════════════╝
) else (
    echo.
    echo ❌ 打包失败，请检查错误信息。
)

echo.
pause
