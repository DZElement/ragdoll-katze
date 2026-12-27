# Rendert fehlende Einzelbilder nach ..\frames. Aufruf: .\render.ps1 -Python <python.exe mit bpy> [-Jobs 4]
param([Parameter(Mandatory)][string]$Python, [int]$Jobs = 4, [ValidateSet('final', 'prev')][string]$Mode = 'final')
$d = $PSScriptRoot
$ps = 0..($Jobs - 1) | ForEach-Object { Start-Process $Python -ArgumentList "`"$d\anims.py`" $Mode $_ $Jobs" -PassThru -NoNewWindow }
$ps | Wait-Process
& $Python "$d\anims.py" names
