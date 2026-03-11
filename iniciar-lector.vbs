' Inicia el agente biometrico ZK9500 sin mostrar ventana CMD
Dim carpeta, python, agente
carpeta = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName) & "\"
python  = carpeta & "python\python.exe"
agente  = carpeta & "agente.py"

CreateObject("WScript.Shell").Run """" & python & """ """ & agente & """", 0, False
