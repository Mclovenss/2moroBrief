<#
.SYNOPSIS
    Deploys The 2moroBrief autonomous YouTube producer to Google Cloud Run Jobs + Cloud Scheduler
    configured for the Always Free tier in us-central1.
.DESCRIPTION
    Idempotently configures:
      - Required GCP APIs (Cloud Run, Cloud Build, Artifact Registry, Secret Manager, Cloud Scheduler, Storage)
      - Dedicated least-privilege service account (twomorobrief-runner)
      - Artifact Registry repo with keepCount=1 cleanup policy to minimize storage
      - Always-Free GCS bucket in us-central1 for persistent cloud_history.json
      - Secret Manager secrets (only 2 active versions, within the 6 Always-Free limit)
      - Cloud Build container image build (2,500 Always-Free build minutes/month)
      - Cloud Run Job (2 vCPU, 4 GiB RAM, 25m timeout)
      - Single Cloud Scheduler cron job (`0 2,14,18,22 * * *` UTC -> 7am/11am/3pm/7pm MT)
#>
[CmdletBinding()]
param(
    [string]$ProjectId = "painted-stoic",
    [string]$Region = "us-central1",
    [string]$RepoName = "twomorobrief",
    [string]$JobName = "twomorobrief-autopilot",
    [string]$SchedulerName = "twomorobrief-daily-schedule",
    [string]$ServiceAccountName = "twomorobrief-runner",
    [switch]$SkipBuild,
    [switch]$TriggerDryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $RepoRoot

$gcloudBin = Join-Path $env:LOCALAPPDATA "Google\Cloud SDK\google-cloud-sdk\bin"
if ((Test-Path (Join-Path $gcloudBin "gcloud.cmd")) -and ($env:Path -notlike "*$gcloudBin*")) {
    $env:Path = "$gcloudBin;$env:Path"
}
if (-not $env:CLOUDSDK_PYTHON -and (Test-Path (Join-Path $RepoRoot ".venv\Scripts\python.exe"))) {
    $env:CLOUDSDK_PYTHON = Join-Path $RepoRoot ".venv\Scripts\python.exe"
}

function Require-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found on PATH. Install Google Cloud CLI first."
    }
}

Require-Command "gcloud"

Write-Host "==> Target Project: $ProjectId | Region: $Region" -ForegroundColor Cyan
gcloud config set project $ProjectId | Out-Null

# 1. Verify billing is linked (Cloud Run + Cloud Build require an active billing account even inside Always Free)
$billingInfo = gcloud billing projects describe $ProjectId --format="value(billingEnabled)" 2>$null
if ($billingInfo -ne "True") {
    throw "Billing is not enabled on project '$ProjectId'. Enable billing (Always Free / $300 trial) at https://console.cloud.google.com/billing/linkedaccount?project=$ProjectId and re-run."
}

# 2. Enable required APIs
Write-Host "==> Enabling Google Cloud APIs..." -ForegroundColor Cyan
gcloud services enable `
    run.googleapis.com `
    cloudbuild.googleapis.com `
    artifactregistry.googleapis.com `
    secretmanager.googleapis.com `
    cloudscheduler.googleapis.com `
    storage.googleapis.com `
    --project=$ProjectId

# 3. Create dedicated least-privilege service account
$ServiceAccountEmail = "$ServiceAccountName@$ProjectId.iam.gserviceaccount.com"
$saExists = gcloud iam service-accounts list --project=$ProjectId --filter="email=$ServiceAccountEmail" --format="value(email)"
if (-not $saExists) {
    Write-Host "==> Creating service account $ServiceAccountEmail..." -ForegroundColor Cyan
    gcloud iam service-accounts create $ServiceAccountName `
        --display-name="2moroBrief Cloud Run Autopilot Runner" `
        --project=$ProjectId
}

# 4. Create Artifact Registry repo (Docker) with cleanup policy keeping only the latest 1 image
$arExists = gcloud artifacts repositories describe $RepoName --location=$Region --project=$ProjectId 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "==> Creating Artifact Registry repository '$RepoName' in $Region..." -ForegroundColor Cyan
    gcloud artifacts repositories create $RepoName `
        --repository-format=docker `
        --location=$Region `
        --description="2moroBrief Cloud Run Autopilot image" `
        --project=$ProjectId
}

$cleanupFile = Join-Path $env:TEMP "2morobrief-ar-cleanup.json"
@'
[
  {
    "name": "keep-latest-only",
    "action": { "type": "Keep" },
    "mostRecentVersions": { "keepCount": 1 }
  },
  {
    "name": "delete-older-images",
    "action": { "type": "Delete" },
    "condition": { "olderThan": "3600s" }
  }
]
'@ | Set-Content -Path $cleanupFile -Encoding UTF8
gcloud artifacts repositories set-cleanup-policies $RepoName `
    --location=$Region `
    --project=$ProjectId `
    --policy=$cleanupFile | Out-Null
Remove-Item $cleanupFile -Force -ErrorAction SilentlyContinue

# 5. Create Always-Free GCS bucket in us-central1 for persistent cloud_history.json
$BucketName = "$ProjectId-2morobrief-state"
gcloud storage buckets describe "gs://$BucketName" --project=$ProjectId 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "==> Creating Always-Free GCS state bucket gs://$BucketName in $Region..." -ForegroundColor Cyan
    gcloud storage buckets create "gs://$BucketName" `
        --project=$ProjectId `
        --location=$Region `
        --uniform-bucket-level-access
}
gcloud storage buckets add-iam-policy-binding "gs://$BucketName" `
    --member="serviceAccount:$ServiceAccountEmail" `
    --role="roles/storage.objectAdmin" | Out-Null

# Seed cloud_history.json if not present yet
$historyExists = gcloud storage ls "gs://$BucketName/cloud_history.json" 2>$null
if ($LASTEXITCODE -ne 0 -and (Test-Path (Join-Path $RepoRoot "cloud_history.json"))) {
    Write-Host "==> Seeding gs://$BucketName/cloud_history.json..." -ForegroundColor Cyan
    gcloud storage cp (Join-Path $RepoRoot "cloud_history.json") "gs://$BucketName/cloud_history.json"
}

# 6. Sync secrets directly from local .env & ~/.hermes/ into Secret Manager (2 active versions total)
function Sync-SecretFromFile([string]$SecretName, [string]$FilePath) {
    gcloud secrets describe $SecretName --project=$ProjectId 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        gcloud secrets create $SecretName --replication-policy="automatic" --project=$ProjectId | Out-Null
    }
    gcloud secrets versions add $SecretName --data-file=$FilePath --project=$ProjectId | Out-Null
    # Destroy older versions so we stay strictly at 2 active versions total (Always Free limit = 6)
    $versions = gcloud secrets versions list $SecretName --project=$ProjectId --filter="state=ENABLED" --sort-by="~createTime" --format="value(name)"
    $versionList = @($versions -split "`r?`n" | Where-Object { $_.Trim() -ne "" })
    if ($versionList.Count -gt 1) {
        foreach ($oldVer in $versionList[1..($versionList.Count - 1)]) {
            gcloud secrets versions destroy $oldVer --secret=$SecretName --project=$ProjectId --quiet 2>$null | Out-Null
        }
    }
    gcloud secrets add-iam-policy-binding $SecretName `
        --member="serviceAccount:$ServiceAccountEmail" `
        --role="roles/secretmanager.secretAccessor" `
        --project=$ProjectId | Out-Null
}

Write-Host "==> Syncing encrypted secrets to Secret Manager..." -ForegroundColor Cyan
$envPath = Join-Path $RepoRoot ".env"
if (-not (Test-Path $envPath)) { throw "Missing $envPath containing GEMINI_API_KEY." }
$geminiKey = ""
foreach ($line in Get-Content $envPath) {
    if ($line -match '^\s*GEMINI_API_KEY\s*=\s*(.+)$') {
        $geminiKey = $Matches[1].Trim().Trim('"').Trim("'")
    }
}
if (-not $geminiKey) { throw "GEMINI_API_KEY not found in $envPath." }

$tmpGemini = Join-Path $env:TEMP ("gemini_key_" + [guid]::NewGuid().ToString("N") + ".txt")
$tmpBundle = Join-Path $env:TEMP ("yt_bundle_" + [guid]::NewGuid().ToString("N") + ".json")
try {
    [System.IO.File]::WriteAllText($tmpGemini, $geminiKey, (New-Object System.Text.UTF8Encoding($false)))
    Sync-SecretFromFile -SecretName "twomorobrief-gemini-api-key" -FilePath $tmpGemini

    $hermesDir = Join-Path $env:USERPROFILE ".hermes"
    $bundleObj = @{
        "youtube_token.json"   = (Get-Content (Join-Path $hermesDir "youtube_token.json") -Raw -Encoding UTF8)
        "youtube_client.json"  = (Get-Content (Join-Path $hermesDir "youtube_client.json") -Raw -Encoding UTF8)
        "youtube_channel.json" = (Get-Content (Join-Path $hermesDir "youtube_channel.json") -Raw -Encoding UTF8)
    }
    $bundleJson = $bundleObj | ConvertTo-Json -Depth 5 -Compress
    [System.IO.File]::WriteAllText($tmpBundle, $bundleJson, (New-Object System.Text.UTF8Encoding($false)))
    Sync-SecretFromFile -SecretName "twomorobrief-youtube-auth-bundle" -FilePath $tmpBundle
}
finally {
    Remove-Item $tmpGemini, $tmpBundle -Force -ErrorAction SilentlyContinue
}

# 7. Build container image in Cloud Build (Always Free 2,500 build-mins/month)
$ImageUri = "$Region-docker.pkg.dev/$ProjectId/$RepoName/$JobName`:latest"
if (-not $SkipBuild) {
    Write-Host "==> Building container image via Cloud Build: $ImageUri" -ForegroundColor Cyan
    gcloud builds submit --tag $ImageUri --timeout=20m --project=$ProjectId .
}

# 8. Deploy Cloud Run Job (2 vCPU / 4 GiB RAM fits well inside Always Free for 4 runs/day)
Write-Host "==> Deploying Cloud Run Job '$JobName' in $Region..." -ForegroundColor Cyan
gcloud run jobs deploy $JobName `
    --image=$ImageUri `
    --region=$Region `
    --project=$ProjectId `
    --service-account=$ServiceAccountEmail `
    --cpu=2 `
    --memory=4Gi `
    --task-timeout=25m `
    --max-retries=1 `
    --tasks=1 `
    --set-env-vars="GCS_STATE_BUCKET=$BucketName,GCS_HISTORY_OBJECT=cloud_history.json,AUTOPILOT_SLOT=auto,AUTOPILOT_PRIVACY=public" `
    --set-secrets="GEMINI_API_KEY=twomorobrief-gemini-api-key:latest,YOUTUBE_AUTH_BUNDLE_JSON=twomorobrief-youtube-auth-bundle:latest"

# Allow the runner SA to invoke the Cloud Run Job from Cloud Scheduler
gcloud run jobs add-iam-policy-binding $JobName `
    --region=$Region `
    --project=$ProjectId `
    --member="serviceAccount:$ServiceAccountEmail" `
    --role="roles/run.invoker" | Out-Null

# 9. Create ONE Cloud Scheduler job (`0 2,14,18,22 * * *` UTC -> 7am, 11am, 3pm, 7pm MT)
$RunUri = "https://$Region-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/$ProjectId/jobs/$JobName`:run"
$schedExists = gcloud scheduler jobs describe $SchedulerName --location=$Region --project=$ProjectId 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "==> Updating Cloud Scheduler job '$SchedulerName'..." -ForegroundColor Cyan
    gcloud scheduler jobs update http $SchedulerName `
        --location=$Region `
        --project=$ProjectId `
        --schedule="0 2,14,18,22 * * *" `
        --time-zone="Etc/UTC" `
        --uri=$RunUri `
        --http-method=POST `
        --oauth-service-account-email=$ServiceAccountEmail
}
else {
    Write-Host "==> Creating Always-Free Cloud Scheduler job '$SchedulerName'..." -ForegroundColor Cyan
    gcloud scheduler jobs create http $SchedulerName `
        --location=$Region `
        --project=$ProjectId `
        --schedule="0 2,14,18,22 * * *" `
        --time-zone="Etc/UTC" `
        --uri=$RunUri `
        --http-method=POST `
        --oauth-service-account-email=$ServiceAccountEmail
}

Write-Host ""
Write-Host "=== 2moroBrief Google Cloud Run Autopilot Deployed ===" -ForegroundColor Green
Write-Host "  Job:       $JobName ($Region)"
Write-Host "  Schedule:  0 2,14,18,22 * * * UTC (7:00 AM, 11:00 AM, 3:00 PM, 7:00 PM MT)"
Write-Host "  History:   gs://$BucketName/cloud_history.json"
Write-Host "  Console:   https://console.cloud.google.com/run/jobs/details/$Region/$JobName/executions?project=$ProjectId"

if ($TriggerDryRun) {
    Write-Host "==> Triggering verification dry-run execution..." -ForegroundColor Cyan
    gcloud run jobs execute $JobName `
        --region=$Region `
        --project=$ProjectId `
        --update-env-vars="AUTOPILOT_PRIVACY=dry_run,AUTOPILOT_SLOT=morning_short" `
        --wait
}
