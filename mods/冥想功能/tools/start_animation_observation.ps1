param(
    [ValidateSet('assignment', 'player-record')]
    [string]$Mode = 'assignment'
)
$ErrorActionPreference = 'Stop'
throw 'Game debugger attachment suspended after the reported crash. See research/PROGRESS_63.md; offline fixtures only.'
$modRoot = Split-Path -Parent $PSScriptRoot
$outputFolder = Join-Path $modRoot 'research/debugger'
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfff')
$stdout = Join-Path $outputFolder ('launch_' + $Mode + '_' + $stamp + '.out')
$stderr = Join-Path $outputFolder ('launch_' + $Mode + '_' + $stamp + '.err')
$pythonPath = Join-Path $modRoot '.venv/Scripts/python.exe'
if ($Mode -eq 'assignment') {
    $scriptPath = Join-Path $PSScriptRoot 'trace_animation_callsite.py'
    $arguments = '"' + $scriptPath + '" --assignment --observe'
} else {
    $scriptPath = Join-Path $PSScriptRoot 'trace_playback_record_id.py'
    $arguments = '"' + $scriptPath + '" --observe --seconds 30'
}
$process = Start-Process -FilePath $pythonPath -ArgumentList $arguments -WorkingDirectory $modRoot -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
$timer = [Diagnostics.Stopwatch]::StartNew()
$armed = $false
$contents = ''
do {
    Start-Sleep -Milliseconds 40
    # Null -notmatch returns an empty collection. Convert to string first so an
    # initially empty log cannot make the readiness loop exit immediately.
    $contents = [string](Get-Content -LiteralPath $stdout -Raw -ErrorAction SilentlyContinue)
    $armed = [bool]($contents -match '(?m)^TRACE_ARMED')
    $process.Refresh()
} while ($timer.ElapsedMilliseconds -lt 7000 -and -not $process.HasExited -and -not $armed)
$stopping = [bool]($contents -match '(?m)^TRACE_STOP_REQUESTED')
[pscustomobject]@{
    pid = $process.Id
    armed = $armed
    stopping = $stopping
    exited = $process.HasExited
    cue_allowed_at_check = ($armed -and -not $stopping -and -not $process.HasExited)
    checked_utc = [DateTime]::UtcNow.ToString('o')
    stdout = $stdout
    stderr = $stderr
    output = $contents
    note = 'The debugger deadline remains autonomous; readiness is only a snapshot.'
} | ConvertTo-Json
