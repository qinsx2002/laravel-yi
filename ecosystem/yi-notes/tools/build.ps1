[CmdletBinding()]
param([string]$TextECode = "TextECode", [string]$Compiler = "eplc", [string]$Python = "python")
$ErrorActionPreference = "Stop"
$app = Split-Path -Parent $PSScriptRoot
& $Python (Join-Path $PSScriptRoot "prepare.py")
if ($LASTEXITCODE -ne 0) { throw "Source composition failed" }
$converter = (Get-Command $TextECode -ErrorAction Stop).Source
$nativeCompiler = (Get-Command $Compiler -ErrorAction Stop).Source
$project = Join-Path $app "build/yi-notes.eproject"
$binaryProject = Join-Path $app "build/yi-notes.e"
$executable = Join-Path $app "build/yi-notes.exe"
if (Test-Path $executable) { Remove-Item $executable -Force }
$restoreOutput = & $converter restore $project $binaryProject 2>&1
$restoreExit = $LASTEXITCODE
$restoreOutput | Tee-Object -FilePath (Join-Path $app "build/restore.log")
if ($restoreExit -ne 0 -or ($restoreOutput -match '\b(fail|crit):')) { throw "TextECode restore failed; see build/restore.log" }
& $nativeCompiler $binaryProject /o $executable
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $executable)) { throw "Native compiler did not produce yi-notes.exe" }
Write-Output "Built $executable"
