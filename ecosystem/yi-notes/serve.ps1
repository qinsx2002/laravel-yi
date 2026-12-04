[CmdletBinding()]
param([int]$Port = 18765, [string]$Database = "")
$ErrorActionPreference = "Stop"
$exe = Join-Path $PSScriptRoot "build/yi-notes.exe"
if (-not (Test-Path $exe)) { throw "Build the native application first. See README.md." }
if (-not $Database) { $Database = Join-Path $PSScriptRoot "storage/notes.sqlite" }
& $exe migrate "--database=$Database"
if ($LASTEXITCODE -ne 0) { throw "Database migration failed: $LASTEXITCODE" }
Write-Output "Yi Notes: http://127.0.0.1:$Port"
& $exe serve "--port=$Port" "--database=$Database"
exit $LASTEXITCODE
