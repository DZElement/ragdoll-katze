# Baut Ragdoll-Katze.exe. Braucht nur Windows 10/11 (.NET Framework 4 ist dabei), kein Python, kein Blender.
param([string]$Out = (Join-Path $PSScriptRoot 'dist\Ragdoll-Katze.exe'))
$ErrorActionPreference = 'Stop'
$r = $PSScriptRoot
$csc = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $csc)) { throw "C#-Compiler nicht gefunden: $csc" }
$missing = Get-Content "$r\frames\names.txt" | Where-Object { $_ -and -not (Test-Path "$r\frames\$_.png") }
if ($missing) { throw "Es fehlen Bilder: $($missing -join ', ')" }

# Alle Bilder und Toene in eine Paketdatei schreiben
$obj = New-Item -ItemType Directory -Force "$r\obj"
$files = @(Get-ChildItem "$r\sounds\*.wav") + @(Get-ChildItem "$r\frames\*.png")
$w = New-Object IO.BinaryWriter ([IO.File]::Create("$obj\cat.pak"))
try {
    $w.Write([int]$files.Count)
    foreach ($f in $files) {
        $k = [Text.Encoding]::UTF8.GetBytes($f.Name); $v = [IO.File]::ReadAllBytes($f.FullName)
        $w.Write([int]$k.Length); $w.Write($k); $w.Write([int]$v.Length); $w.Write($v)
    }
} finally { $w.Close() }

New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
& $csc /nologo /optimize+ /target:winexe /codepage:65001 "/out:$Out" "/win32icon:$r\src\cat.ico" "/resource:$obj\cat.pak,cat.pak" /r:System.Windows.Forms.dll /r:System.Drawing.dll "$r\src\Cat.cs"
if ($LASTEXITCODE -ne 0) { throw 'Übersetzen fehlgeschlagen' }
"Fertig: $Out ($($files.Count) Dateien im Paket)"
