# Portable entry point for Claude, Codex, Antigravity, or a human terminal.
# Usage: ./produce.ps1 doctor | ./produce.ps1 run --brief ... --run-dir ...
$ErrorActionPreference = 'Stop'
$runtime = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $runtime)) {
    $runtime = (Get-Command python -ErrorAction SilentlyContinue).Source
}
if (-not $runtime) { throw 'Create .venv and install requirements-production.txt first. See PRODUCTION.md.' }
& $runtime (Join-Path $PSScriptRoot 'pipeline.py') @args
exit $LASTEXITCODE
