param(
    [int]$Port = 8765
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PyExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$ServerPy = Join-Path $RepoRoot "hub\server.py"
$Url = "http://127.0.0.1:$Port"

# If Hub is already listening, simply open browser to it
try {
    $null = Invoke-WebRequest -Uri "$Url/api/overview" -TimeoutSec 2 -UseBasicParsing
    Write-Host "2moroBrief Command Hub is already running at $Url - opening browser..."
    Start-Process $Url
    exit 0
} catch {
    # Not running yet; start it below
}

Write-Host "Starting 2moroBrief Command Hub at $Url ..."
& $PyExe $ServerPy --port $Port --open
