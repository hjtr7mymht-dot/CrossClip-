' CrossClip 一键隐藏启动脚本
' 双击此文件：自动放行防火墙 + 后台托盘运行
' 无控制台窗口，系统托盘中可见

Set objShell = CreateObject("WScript.Shell")
strPath = objShell.CurrentDirectory

' 优先使用 .venv 中的 pythonw（无窗口），否则使用系统 pythonw
strPythonw = strPath & "\.venv\Scripts\pythonw.exe"
Set objFSO = CreateObject("Scripting.FileSystemObject")

If objFSO.FileExists(strPythonw) Then
    ' 使用虚拟环境，托盘模式
    objShell.Run """" & strPythonw & """ """ & strPath & "\crossclip_launcher.py"" --tray", 0, False
Else
    ' 回退到系统 pythonw，托盘模式
    objShell.Run "pythonw """ & strPath & "\crossclip_launcher.py"" --tray", 0, False
End If

Set objShell = Nothing
Set objFSO = Nothing
