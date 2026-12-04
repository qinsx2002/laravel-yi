[CmdletBinding()]
param([string]$Python = "python", [string]$OutputDirectory)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$executable = Join-Path $projectRoot "build/laravel-yi.exe"
if (-not (Test-Path -LiteralPath $executable)) { throw "Native executable is missing: $executable" }
if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path ([IO.Path]::GetTempPath()) ("laravel-yi-tests-" + [Guid]::NewGuid())
}
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$database = Join-Path $OutputDirectory "notes.sqlite"
$listener = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback, 0)
$listener.Start()
$testPort = $listener.LocalEndpoint.Port
$listener.Stop()
$server = $null
$testExitCode = 1
Push-Location $projectRoot
try {
    & $executable migrate "--database=$database"
    if ($LASTEXITCODE -ne 0) { throw "Native migration failed" }
    $server = Start-Process -FilePath $executable -PassThru -WorkingDirectory $projectRoot `
        -ArgumentList @("serve", "--host=127.0.0.1", "--port=$testPort", "`"--database=$database`"") `
        -RedirectStandardOutput (Join-Path $OutputDirectory "server.log") `
        -RedirectStandardError (Join-Path $OutputDirectory "server-error.log")
    $deadline = [DateTime]::UtcNow.AddSeconds(10)
    $ready = $false
    while (-not $ready -and [DateTime]::UtcNow -lt $deadline) {
        if ($server.HasExited) { throw "Native server exited with code $($server.ExitCode)" }
        $client = New-Object Net.Sockets.TcpClient
        try {
            $client.Connect("127.0.0.1", $testPort)
            $ready = $true
        } catch [Net.Sockets.SocketException] {
            Start-Sleep -Milliseconds 100
        } finally {
            $client.Dispose()
        }
    }
    if (-not $ready) { throw "Native server did not start within 10 seconds" }
    & $Python "tests/run_http.py" "--base-url=http://127.0.0.1:$testPort" `
        --output (Join-Path $OutputDirectory "http.json")
    $testExitCode = $LASTEXITCODE
} finally {
    if ($null -ne $server -and -not $server.HasExited) {
        Stop-Process -Id $server.Id -Force
        $server.WaitForExit()
    }
    Pop-Location
}
if ($testExitCode -eq 0) {
    & $Python (Join-Path $projectRoot "tests/check_native_process.py") --executable $executable `
        --output (Join-Path $OutputDirectory "process.json")
    $testExitCode = $LASTEXITCODE
}
Write-Output "Native test artifacts: $OutputDirectory"
exit $testExitCode

