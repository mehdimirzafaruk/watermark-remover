' Silent launcher: runs main.py with pythonw.exe (no console window)
Set objShell = CreateObject("WScript.Shell")
Set objFso = CreateObject("Scripting.FileSystemObject")
strScriptDir = objFso.GetParentFolderName(WScript.ScriptFullName)
objShell.CurrentDirectory = strScriptDir
objShell.Run "pythonw.exe """ & strScriptDir & "\main.py""", 0, False
