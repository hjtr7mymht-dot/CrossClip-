@echo off
cd /d "%~dp0"

:: 选择 Python（优先 .venv）
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" "gui_launcher.pyw"
) else if exist ".venv\Scripts\python.exe" (
    start "" ".venv\Scripts\python.exe" "gui_launcher.pyw"
) else (
    start "" pythonw "gui_launcher.pyw" 2>nul || start "" python "gui_launcher.pyw"
)
