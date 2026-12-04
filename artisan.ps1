[CmdletBinding()]
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$CommandArguments)

$ErrorActionPreference = "Stop"
$executable = Join-Path $PSScriptRoot "build/laravel-yi.exe"
if (-not (Test-Path -LiteralPath $executable)) {
    throw "Missing native executable. Run tools/build.ps1 first."
}
Push-Location $PSScriptRoot
try {
    & $executable @CommandArguments
    $nativeExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $nativeExitCode

