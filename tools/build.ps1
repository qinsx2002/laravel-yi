[CmdletBinding()]
param(
    [string]$Compiler = "eplc",
    [string]$TextECode = "TextECode",
    [switch]$Static
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$compilerPath = (Get-Command $Compiler -ErrorAction Stop).Source
$converterPath = (Get-Command $TextECode -ErrorAction Stop).Source
$buildDirectory = Join-Path $projectRoot "build"
$binaryProject = Join-Path $buildDirectory "laravel-yi.e"
$executable = Join-Path $buildDirectory "laravel-yi.exe"
New-Item -ItemType Directory -Force -Path $buildDirectory | Out-Null
foreach ($oldArtifact in @($binaryProject, $executable)) {
    if (Test-Path -LiteralPath $oldArtifact) {
        Remove-Item -LiteralPath $oldArtifact -Force
    }
}

Push-Location $projectRoot
try {
    $restoreOutput = & $converterPath restore "laravel-yi.eproject" $binaryProject 2>&1
    $restoreExitCode = $LASTEXITCODE
    $restoreOutput | Tee-Object -FilePath (Join-Path $buildDirectory "restore.log")
    if ($restoreExitCode -ne 0 -or ($restoreOutput -match '\b(fail|crit):')) {
        throw "TextECode restore failed. See build/restore.log."
    }
    if (-not (Test-Path -LiteralPath $binaryProject)) {
        throw "TextECode did not generate the binary project."
    }
    $compilerArguments = @($binaryProject, "/o", $executable)
    if ($Static) { $compilerArguments += "/static" }
    & $compilerPath @compilerArguments
    if ($LASTEXITCODE -ne 0) { throw "Native compilation failed: $LASTEXITCODE" }
    if (-not (Test-Path -LiteralPath $executable)) {
        throw "Compiler did not generate build/laravel-yi.exe."
    }
    Write-Output "Built: $executable"
} finally {
    Pop-Location
}

