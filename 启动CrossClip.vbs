' ============================================================
' CrossClip 一键启动
' ============================================================
' 双击此文件 → 自动启动漂亮的 GUI 界面
' 无需命令行窗口，无需任何手动步骤
'
' 用法：直接双击即可
' ============================================================

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

strPath = objShell.CurrentDirectory

' 优先使用项目虚拟环境中的 Python
strPythonw = strPath & "\.venv\Scripts\pythonw.exe"

If objFSO.FileExists(strPythonw) Then
    ' 使用虚拟环境 pythonw（无控制台窗口）
    objShell.Run """" & strPythonw & """ """ & strPath & "\gui_launcher.pyw""", 1, False
Else
    ' 回退：尝试系统 pythonw
    objShell.Run "pythonw """ & strPath & "\gui_launcher.pyw""", 1, False
End If

Set objShell = Nothing
Set objFSO = Nothing
