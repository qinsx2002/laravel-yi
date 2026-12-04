[CmdletBinding()]
param([string]$OutputPath)

$ErrorActionPreference = "Stop"
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class YiNativeProbe {
    [DllImport("kernel32.dll", CharSet=CharSet.Ansi)]
    public static extern IntPtr LoadLibrary(string name);
    [DllImport("kernel32.dll", CharSet=CharSet.Ansi, ExactSpelling=true)]
    public static extern IntPtr GetProcAddress(IntPtr module, string name);
    [DllImport("kernel32.dll")]
    public static extern bool FreeLibrary(IntPtr module);
    [DllImport("winsqlite3.dll", CallingConvention=CallingConvention.Cdecl)]
    public static extern IntPtr sqlite3_libversion();
    [DllImport("winsqlite3.dll", CallingConvention=CallingConvention.Cdecl)]
    public static extern int sqlite3_open_v2(byte[] name, out IntPtr db, int flags, IntPtr vfs);
    [DllImport("winsqlite3.dll", CallingConvention=CallingConvention.Cdecl)]
    public static extern int sqlite3_prepare_v2(IntPtr db, byte[] sql, int length, out IntPtr stmt, IntPtr tail);
    [DllImport("winsqlite3.dll", CallingConvention=CallingConvention.Cdecl)]
    public static extern int sqlite3_bind_text(IntPtr stmt, int index, byte[] text, int length, IntPtr destructor);
    [DllImport("winsqlite3.dll", CallingConvention=CallingConvention.Cdecl)]
    public static extern int sqlite3_step(IntPtr stmt);
    [DllImport("winsqlite3.dll", CallingConvention=CallingConvention.Cdecl)]
    public static extern IntPtr sqlite3_column_text(IntPtr stmt, int index);
    [DllImport("winsqlite3.dll", CallingConvention=CallingConvention.Cdecl)]
    public static extern int sqlite3_finalize(IntPtr stmt);
    [DllImport("winsqlite3.dll", CallingConvention=CallingConvention.Cdecl)]
    public static extern int sqlite3_close(IntPtr db);
}
'@

function Assert-Export([string]$Library, [string[]]$Names) {
    $module = [YiNativeProbe]::LoadLibrary($Library)
    if ($module -eq [IntPtr]::Zero) { throw "Cannot load $Library" }
    try {
        foreach ($name in $Names) {
            if ([YiNativeProbe]::GetProcAddress($module, $name) -eq [IntPtr]::Zero) {
                throw "Missing export: $Library!$name"
            }
        }
    } finally {
        if (-not [YiNativeProbe]::FreeLibrary($module)) { throw "FreeLibrary failed: $Library" }
    }
}

function Test-SqliteUtf8 {
    $db = [IntPtr]::Zero
    $stmt = [IntPtr]::Zero
    $utf8 = [Text.Encoding]::UTF8
    $sample = [char]0x4E2D + [string][char]0x6587 + [char]::ConvertFromUtf32(0x1F600) + "'; DROP TABLE notes;--"
    try {
        $code = [YiNativeProbe]::sqlite3_open_v2($utf8.GetBytes(":memory:`0"), [ref]$db, 6, [IntPtr]::Zero)
        if ($code -ne 0) { throw "sqlite3_open_v2: $code" }
        $sql = $utf8.GetBytes("SELECT ?`0")
        $code = [YiNativeProbe]::sqlite3_prepare_v2($db, $sql, -1, [ref]$stmt, [IntPtr]::Zero)
        if ($code -ne 0) { throw "sqlite3_prepare_v2: $code" }
        $value = $utf8.GetBytes($sample)
        $code = [YiNativeProbe]::sqlite3_bind_text($stmt, 1, $value, $value.Length, [IntPtr](-1))
        if ($code -ne 0) { throw "sqlite3_bind_text: $code" }
        if ([YiNativeProbe]::sqlite3_step($stmt) -ne 100) { throw "sqlite3_step did not return a row" }
        $pointer = [YiNativeProbe]::sqlite3_column_text($stmt, 0)
        $bytes = New-Object byte[] $value.Length
        [Runtime.InteropServices.Marshal]::Copy($pointer, $bytes, 0, $bytes.Length)
        if ($utf8.GetString($bytes) -cne $sample) { throw "SQLite UTF-8 round trip failed" }
        return $true
    } finally {
        if ($stmt -ne [IntPtr]::Zero -and [YiNativeProbe]::sqlite3_finalize($stmt) -ne 0) {
            throw "sqlite3_finalize failed"
        }
        if ($db -ne [IntPtr]::Zero -and [YiNativeProbe]::sqlite3_close($db) -ne 0) {
            throw "sqlite3_close failed"
        }
    }
}

$sqliteExports = @("sqlite3_open_v2", "sqlite3_close", "sqlite3_prepare_v2", "sqlite3_bind_text",
    "sqlite3_step", "sqlite3_finalize", "sqlite3_column_int64", "sqlite3_column_text",
    "sqlite3_last_insert_rowid", "sqlite3_changes", "sqlite3_errmsg")
$socketExports = @("WSAStartup", "WSACleanup", "WSAGetLastError", "socket", "htons", "inet_addr",
    "bind", "listen", "accept", "recv", "send", "closesocket")
Assert-Export "winsqlite3.dll" $sqliteExports
Assert-Export "ws2_32.dll" $socketExports
$roundTrip = Test-SqliteUtf8
$result = [ordered]@{
    check = "windows_native_dependencies"
    passed = $true
    pointer_bits = [IntPtr]::Size * 8
    sqlite_version = [Runtime.InteropServices.Marshal]::PtrToStringAnsi([YiNativeProbe]::sqlite3_libversion())
    exports_checked = $sqliteExports.Count + $socketExports.Count
    utf8_parameter_round_trip = $roundTrip
    native_yi_compilation = "not_performed"
}
$json = $result | ConvertTo-Json
Write-Output $json
if ($OutputPath) { [IO.File]::WriteAllText($OutputPath, $json, (New-Object Text.UTF8Encoding($false))) }

