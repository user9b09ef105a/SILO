param(
  [ValidateRange(1,65535)]
  [int]$DeskPort = 8787,

  [ValidateRange(1,65535)]
  [int]$PreviewPort = 4000,

  [string]$BaseUrl = '/SILO',
  [switch]$NoOpen,
  [switch]$Pull,
  [switch]$Rebuild,
  [switch]$CleanBuild
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
if ((Split-Path -Leaf $repo) -in @('SILO-test','SILO-dev','SILO-stage','SILO-records')) { throw 'Desk is reserved for production. Use the independent staging preview.' }
if (Test-Path -LiteralPath (Join-Path $repo '.git')) {
  $remotes = @(& git remote)
  if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect local repository.' }
  if ($remotes -contains 'origin') {
    $origin = (& git remote get-url origin | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $origin -notin @('https://github.com/user9b09ef105a/SILO','https://github.com/user9b09ef105a/SILO.git','git@github.com:user9b09ef105a/SILO','git@github.com:user9b09ef105a/SILO.git')) { throw 'Desk runtime is reserved for the production workspace. Use an isolated preview container for other repositories.' }
  }
}
. (Join-Path $PSScriptRoot 'docker-preview-common.ps1')

# Fail before any Docker build if a source check fails.
& (Join-Path $PSScriptRoot 'test-powershell.ps1')
& (Join-Path $PSScriptRoot 'check.ps1')
Assert-SiloDocker
Stop-SiloDeskAgent -Repo $repo
if ([string]::IsNullOrWhiteSpace($BaseUrl)) { $BaseUrl = '' }
elseif (-not $BaseUrl.StartsWith('/')) { throw 'BaseUrl must be empty or start with /.' }
if ($BaseUrl.Length -gt 1) { $BaseUrl = $BaseUrl.TrimEnd('/') }

$previewPath = if ([string]::IsNullOrWhiteSpace($BaseUrl)) { '/' } else { "$BaseUrl/" }
$previewUrl = "http://127.0.0.1:$PreviewPort$previewPath"
$deskUrl = "http://127.0.0.1:$DeskPort/"

$deskRoot = Join-Path $repo '.silo\desk'
New-Item -ItemType Directory -Force -Path $deskRoot | Out-Null
$tokenFile = Join-Path $deskRoot 'agent.token'
if (-not (Test-Path -LiteralPath $tokenFile -PathType Leaf)) {
  $token = ([Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N'))
  [System.IO.File]::WriteAllText($tokenFile, $token, (New-Object System.Text.UTF8Encoding($false)))
}
$token = (Get-Content -LiteralPath $tokenFile -Raw -Encoding UTF8).Trim()
if ($token -notmatch '^[a-f0-9]{64}$') { throw 'Invalid SILO Desk host-agent token. Delete .silo\desk\agent.token and start Desk again.' }

$env:SILO_PREVIEW_PORT = [string]$PreviewPort
$env:SILO_PREVIEW_BASEURL = $BaseUrl
$env:SILO_LIVERELOAD_PORT = '35729'
$env:SILO_INCLUDE_DRAFTS = '1'
$env:SILO_ENABLE_LIVERELOAD = '0'
$env:SILO_DESK_PORT = [string]$DeskPort
$env:SILO_PREVIEW_ORIGIN = "http://127.0.0.1:$PreviewPort"
$env:SILO_DESK_AGENT_TOKEN = $token
$lifecycleRoot = Join-Path (Split-Path -Parent (Split-Path -Parent $repo)) 'SILO-BACKUPS\Lifecycle'
New-Item -ItemType Directory -Force -Path $lifecycleRoot | Out-Null
if ((Get-Item -LiteralPath $lifecycleRoot).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Lifecycle folder may not be a junction or symlink.' }
$env:SILO_LIFECYCLE_HOST_ROOT = $lifecycleRoot
New-Item -ItemType Directory -Force -Path (Join-Path $deskRoot 'release\site') | Out-Null

$compose = Get-SiloPreviewComposeArgs -Repo $repo
if ($Pull -or $Rebuild -or $CleanBuild) {
  $buildArgs = @('build')
  if ($Pull) { $buildArgs += '--pull' }
  if ($CleanBuild) { $buildArgs += '--no-cache' }
  Invoke-SiloDockerChecked ($compose + $buildArgs + @('preview','desk'))
}
else {
  $missingServices = @()
  $previewImages = @(& docker image ls --quiet --filter 'reference=silo-publishing-preview:1.54.0')
  if ($LASTEXITCODE -ne 0) { throw 'Could not inspect SILO preview images.' }
  if ($previewImages.Count -eq 0) { $missingServices += 'preview' }

  $deskImages = @(& docker image ls --quiet --filter 'reference=silo-publishing-desk:1.54.0')
  if ($LASTEXITCODE -ne 0) { throw 'Could not inspect SILO Desk images.' }
  if ($deskImages.Count -eq 0) { $missingServices += 'desk' }
  if ($missingServices.Count -gt 0) {
    Write-Host ("Building missing SILO image(s): {0}" -f ($missingServices -join ', ')) -ForegroundColor Cyan
    Invoke-SiloDockerChecked ($compose + @('build') + $missingServices)
  }
  else {
    Write-Host 'Reusing existing SILO preview and Desk images — no rebuild needed.' -ForegroundColor DarkGray
  }
}
Invoke-SiloDockerChecked ($compose + @('run','--rm','--no-deps','preview','bundle','exec','ruby','/opt/silo/test-ruby-runtime.rb'))
if ($Rebuild -or $Pull -or $CleanBuild) {
  Invoke-SiloDockerChecked ($compose + @('run','--rm','--no-deps','preview','bundle','exec','ruby','/workspace/scripts/test-profile-readme.rb'))
  Invoke-SiloDockerChecked ($compose + @('run','--rm','--no-deps','preview','bundle','exec','ruby','/workspace/scripts/test-site-build.rb'))
}
Invoke-SiloDockerChecked ($compose + @('run','--rm','--no-deps','preview','bundle','exec','jekyll','build','--source','/workspace','--config','/workspace/_config.yml,/workspace/_config.preview.yml','--drafts','--strict_front_matter','--disable-disk-cache','--baseurl',$BaseUrl,'--destination','/tmp/silo-preflight'))
Invoke-SiloDockerChecked ($compose + @('up','-d','--remove-orphans','preview','release-preview','redis','desk','desk-worker','desk-beat'))

$pidFile = Join-Path $deskRoot 'agent.pid'
Remove-Item -LiteralPath (Join-Path $deskRoot 'agent.stop') -Force -ErrorAction SilentlyContinue

$agentPath = Join-Path $PSScriptRoot 'desk-agent.ps1'
$agentArgs = '-NoProfile -ExecutionPolicy Bypass -File "{0}" -Repo "{1}" -DeskUrl "{2}" -Token "{3}"' -f $agentPath, $repo, $deskUrl.TrimEnd('/'), $token
$agentProc = Start-Process -FilePath 'powershell.exe' -ArgumentList $agentArgs -WindowStyle Hidden -PassThru
Set-Content -LiteralPath $pidFile -Value ([string]$agentProc.Id) -Encoding ASCII
Write-Host ("Started SILO Desk HTTP host agent (PID {0})." -f $agentProc.Id) -ForegroundColor DarkGray

function Show-ServiceTail([string]$Service) {
  try {
    Write-Host ''
    Write-Host ("Recent {0} logs:" -f $Service) -ForegroundColor Yellow
    & docker @($compose + @('logs','--no-color','--tail','80',$Service))
  }
  catch {
    Write-Warning ("Could not collect {0} logs: {1}" -f $Service, $_.Exception.Message)
  }
}

function Wait-Url([string]$Url, [string]$Name, [string]$Service) {
  for ($i = 0; $i -lt 75; $i++) {
    try {
      $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
      if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 300) { return }
    }
    catch { Start-Sleep -Milliseconds 800 }
  }
  Show-ServiceTail -Service $Service
  throw "$Name did not become ready at $Url"
}

Write-Host 'Waiting for SILO preview, Redis, Django Desk, WebSocket and Celery workers...' -ForegroundColor Cyan
Wait-Url -Url $previewUrl -Name 'SILO preview' -Service 'preview'
Wait-Url -Url ($deskUrl + 'api/health') -Name 'SILO Desk' -Service 'desk'

# Give the host agent a short chance to establish its HTTP heartbeat.
for ($i = 0; $i -lt 15; $i++) {
  try {
    $bootstrap = Invoke-RestMethod -Uri ($deskUrl + 'api/bootstrap') -Method Get -TimeoutSec 2
    if ($bootstrap.agent.running) { break }
  }
  catch {}
  Start-Sleep -Milliseconds 300
}

Write-Host ''
Write-Host 'SILO Desk is ready — reactive Django + Channels + Redis + Celery.' -ForegroundColor Green
Write-Host "Desk:    $deskUrl" -ForegroundColor Cyan
Write-Host "Preview: $previewUrl" -ForegroundColor Cyan
Write-Host 'Author preview includes drafts. Execute builds a separate Git-only release preview at http://127.0.0.1:4001/SILO/.' -ForegroundColor DarkGray
Write-Host 'Autosave/session state is isolated from the Jekyll source watcher.' -ForegroundColor DarkGray
Write-Host 'Exact preview rebuilds only when you explicitly request Preview.' -ForegroundColor DarkGray
Write-Host 'Protected Git/GitHub actions remain on the Windows host agent.' -ForegroundColor DarkGray
Write-Host ''
Write-Host 'Stop Desk: .\scripts\desk-stop.ps1' -ForegroundColor DarkGray
Write-Host 'Desk logs: .\scripts\desk-logs.ps1' -ForegroundColor DarkGray

if (-not $NoOpen) { Start-Process $deskUrl }
