<#
.SYNOPSIS
    Runs one scheduled 2moroBrief slot locally on Windows with a process lock,
    timestamped logs, duplicate-slot guard, and automatic git history sync.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("morning_short", "midday_longform", "afternoon_short", "evening_short")]
    [string]$Slot,

    [ValidateSet("public", "private", "dry_run")]
    [string]$Privacy = "public",

    [switch]$PreflightOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $RepoRoot

$LogDir = Join-Path $RepoRoot "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$DateStamp = Get-Date -Format "yyyy-MM-dd"
$LogFile = Join-Path $LogDir "autopilot_${DateStamp}_${Slot}.log"
$LatestLog = Join-Path $LogDir "latest.log"

function Write-Log([string]$Message) {
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $line = "[$ts] $Message"
    try {
        Add-Content -Path $LogFile -Value $line -Encoding UTF8 -ErrorAction SilentlyContinue
    }
    catch {}
    Write-Host $line
}

function Sync-LatestLog {
    try {
        if (Test-Path $LogFile) {
            Copy-Item -Path $LogFile -Destination $LatestLog -Force -ErrorAction SilentlyContinue
        }
    }
    catch {}
}

function Invoke-LoggedCommand([string]$Exe, [string[]]$CmdArgs) {
    # PowerShell 5.1 turns native stderr lines (e.g. Python FutureWarning) into terminating
    # errors when ErrorActionPreference=Stop + 2>&1; capture cleanly and enforce $LASTEXITCODE.
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Exe @CmdArgs 2>&1 | ForEach-Object { Write-Log "$_" }
        return $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $prevPref
    }
}

# Keep Windows awake (system required, display optional) during renders so sleep never aborts a run
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class SleepGuard {
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern uint SetThreadExecutionState(uint esFlags);
    public const uint ES_CONTINUOUS = 0x80000000;
    public const uint ES_SYSTEM_REQUIRED = 0x00000001;
}
"@ -ErrorAction SilentlyContinue

# Named system mutex ensures catch-up slots after PC wake run sequentially, never overlapping
$mutexCreated = $false
$mutex = New-Object System.Threading.Mutex($false, "Global\2moroBriefLocalAutopilot", [ref]$mutexCreated)
$acquired = $false

try {
    try { [SleepGuard]::SetThreadExecutionState([SleepGuard]::ES_CONTINUOUS -bor [SleepGuard]::ES_SYSTEM_REQUIRED) | Out-Null } catch {}
    Write-Log "=== Starting 2moroBrief Local Autopilot | slot=$Slot | privacy=$Privacy ==="
    # Wait up to 40 minutes if another catch-up slot is finishing
    try {
        $acquired = $mutex.WaitOne([TimeSpan]::FromMinutes(40))
    }
    catch [System.Threading.AbandonedMutexException] {
        $acquired = $true
    }
    if (-not $acquired) {
        Write-Log "Timed out waiting for another autopilot slot to finish; exiting."
        exit 1
    }

    $PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path $PythonExe)) {
        throw "Python venv not found at $PythonExe"
    }

    # Ensure Node, Git, FFmpeg, and Antigravity OAuth CLI (agy) are available in non-interactive scheduled sessions
    $extraPaths = @(
        "$env:LOCALAPPDATA\agy\bin",
        "C:\Program Files\nodejs",
        "C:\Program Files\Git\cmd",
        "C:\Users\comin\Documents\The Painted Stoic\tools\ffmpeg\bin"
    )
    foreach ($p in $extraPaths) {
        if ((Test-Path $p) -and ($env:Path -notlike "*$p*")) {
            $env:Path = "$p;$env:Path"
        }
    }

    $env:PYTHONWARNINGS = "ignore::FutureWarning"

    Write-Log "Running pipeline doctor..."
    $rc = Invoke-LoggedCommand $PythonExe @((Join-Path $RepoRoot "pipeline.py"), "doctor")
    if ($rc -ne 0) { throw "pipeline.py doctor failed with exit code $rc" }

    if ($Privacy -ne "dry_run") {
        Write-Log "Verifying YouTube OAuth token..."
        $rc = Invoke-LoggedCommand $PythonExe @((Join-Path $RepoRoot "pipeline.py"), "youtube-auth")
        if ($rc -ne 0) { throw "pipeline.py youtube-auth failed with exit code $rc (Reconnect via Hub or run '.\.venv\Scripts\python.exe pipeline.py youtube-auth --connect')" }
    }

    if ($PreflightOnly) {
        Write-Log "Preflight checks passed (PreflightOnly)."
        exit 0
    }

    # Refresh live YouTube Analytics insights once per morning so scripts continuously adapt from real retention data
    if ($Slot -eq "morning_short" -and (Test-Path (Join-Path $RepoRoot "scripts\analytics_coach.py"))) {
        Write-Log "Refreshing live YouTube Analytics retention insights..."
        Invoke-LoggedCommand $PythonExe @((Join-Path $RepoRoot "scripts\analytics_coach.py")) | Out-Null
    }

    # Weekly Sunday morning 48h underperformer title + thumbnail rescue (max 2 stalled videos/week)
    if ($Slot -eq "morning_short" -and ((Get-Date).DayOfWeek -eq "Sunday") -and (Test-Path (Join-Path $RepoRoot "scripts\rescue_underperformers.py"))) {
        Write-Log "Running weekly 48h underperformer title/thumbnail rescue..."
        Invoke-LoggedCommand $PythonExe @((Join-Path $RepoRoot "scripts\rescue_underperformers.py"), "--apply", "--max", "2") | Out-Null
    }

    Write-Log "Running scripts/cloud_autopilot.py --slot $Slot --privacy $Privacy --skip-if-published"
    $rc = Invoke-LoggedCommand $PythonExe @(
        (Join-Path $RepoRoot "scripts\cloud_autopilot.py"),
        "--slot", $Slot,
        "--privacy", $Privacy,
        "--skip-if-published"
    )
    if ($rc -ne 0) {
        Write-Log "First attempt failed (exit $rc); retrying once in 45 seconds..."
        Start-Sleep -Seconds 45
        $rc = Invoke-LoggedCommand $PythonExe @(
            (Join-Path $RepoRoot "scripts\cloud_autopilot.py"),
            "--slot", $Slot,
            "--privacy", $Privacy,
            "--skip-if-published"
        )
        if ($rc -ne 0) { throw "cloud_autopilot.py failed after retry with exit code $rc" }
    }

    # Keep private GitHub backup in sync with updated cloud_history.json
    if ($Privacy -ne "dry_run" -and (Get-Command git -ErrorAction SilentlyContinue)) {
        $prevPref = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        & git diff --quiet cloud_history.json
        $diffRc = $LASTEXITCODE
        $ErrorActionPreference = $prevPref
        if ($diffRc -ne 0) {
            Write-Log "Syncing updated cloud_history.json to origin/main..."
            Invoke-LoggedCommand "git" @("add", "cloud_history.json") | Out-Null
            Invoke-LoggedCommand "git" @("commit", "-m", "chore(local-autopilot): record $DateStamp $Slot in cloud_history.json") | Out-Null
            Invoke-LoggedCommand "git" @("pull", "--rebase", "--autostash", "origin", "main") | Out-Null
            Invoke-LoggedCommand "git" @("push", "origin", "main") | Out-Null
        }
    }

    # Keep 14-day intermediate disk hygiene and refresh logs/daily_status.md after each run
    if (Test-Path (Join-Path $RepoRoot "scripts\maintenance_hygiene.py")) {
        Write-Log "Running 14-day disk hygiene and refreshing daily_status.md..."
        Invoke-LoggedCommand $PythonExe @((Join-Path $RepoRoot "scripts\maintenance_hygiene.py"), "--keep-days", "14") | Out-Null
    }

    Write-Log "=== Completed 2moroBrief Local Autopilot | slot=$Slot ==="
}
catch {
    Write-Log "ERROR: $($_.Exception.Message)"
    exit 1
}
finally {
    try { [SleepGuard]::SetThreadExecutionState([SleepGuard]::ES_CONTINUOUS) | Out-Null } catch {}
    Sync-LatestLog
    if ($acquired) {
        try { $mutex.ReleaseMutex() } catch {}
    }
    $mutex.Dispose()
}
