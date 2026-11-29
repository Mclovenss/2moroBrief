<#
.SYNOPSIS
    Installs (or removes) the 4 daily zero-cost local Windows Task Scheduler jobs
    for The 2moroBrief under \2moroBrief\.
.DESCRIPTION
    Daily schedule (local system time — Mountain Time):
      - 07:00 AM -> morning_short    (Short: uap / supernatural)
      - 11:00 AM -> midday_longform  (Long-Form 16:9: rotating all 5 lanes)
      - 03:00 PM -> afternoon_short  (Short: conspiracy / scifi)
      - 07:00 PM -> evening_short    (Short: tech / uap)

    Uses StartWhenAvailable so if the PC was asleep at a scheduled time, Windows
    automatically catches up as soon as the PC wakes (sequentially via mutex,
    with --skip-if-published preventing duplicates).
#>
[CmdletBinding()]
param(
    [switch]$Uninstall
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$RunnerScript = Join-Path $RepoRoot "scripts\local_autopilot_runner.ps1"
$TaskPath = "\2moroBrief\"

$Slots = @(
    @{ Name = "2moroBrief_01_MorningShort";   Slot = "morning_short";   Time = "07:00"; Desc = "7:00 AM daily Short (uap / supernatural)" },
    @{ Name = "2moroBrief_02_MiddayLongform"; Slot = "midday_longform"; Time = "11:00"; Desc = "11:00 AM daily Short (Mon-Sat) / Long-Form 16:9 (Sunday)" },
    @{ Name = "2moroBrief_03_AfternoonShort"; Slot = "afternoon_short"; Time = "15:00"; Desc = "3:00 PM daily Short (conspiracy / scifi)" },
    @{ Name = "2moroBrief_04_EveningShort";   Slot = "evening_short";   Time = "19:00"; Desc = "7:00 PM daily Short (tech / uap)" }
)

if ($Uninstall) {
    foreach ($s in $Slots) {
        if (Get-ScheduledTask -TaskPath $TaskPath -TaskName $s.Name -ErrorAction SilentlyContinue) {
            Unregister-ScheduledTask -TaskPath $TaskPath -TaskName $s.Name -Confirm:$false
            Write-Host "Removed scheduled task $($s.Name)" -ForegroundColor Yellow
        }
    }
    exit 0
}

if (-not (Test-Path $RunnerScript)) {
    throw "Runner script not found at $RunnerScript"
}

$CurrentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

foreach ($s in $Slots) {
    $argString = "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$RunnerScript`" -Slot $($s.Slot) -Privacy public"
    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $argString -WorkingDirectory $RepoRoot
    $trigger = New-ScheduledTaskTrigger -Daily -At $s.Time
    $settings = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -StartWhenAvailable `
        -MultipleInstances Queue `
        -ExecutionTimeLimit (New-TimeSpan -Hours 1)
    $principal = New-ScheduledTaskPrincipal -UserId $CurrentUser -LogonType Interactive -RunLevel Limited

    Register-ScheduledTask `
        -TaskPath $TaskPath `
        -TaskName $s.Name `
        -Action $action `
        -Trigger $trigger `
        -Settings $settings `
        -Principal $principal `
        -Description "The 2moroBrief Zero-Cost Local Autopilot — $($s.Desc)" `
        -Force | Out-Null

    Write-Host "Registered $($s.Name) at $($s.Time) ($($s.Desc))" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== Active 2moroBrief Local Scheduled Tasks ===" -ForegroundColor Cyan
Get-ScheduledTask -TaskPath $TaskPath | ForEach-Object {
    $info = Get-ScheduledTaskInfo -TaskPath $TaskPath -TaskName $_.TaskName
    [PSCustomObject]@{
        TaskName    = $_.TaskName
        State       = $_.State
        NextRunTime = $info.NextRunTime
    }
} | Format-Table -AutoSize
