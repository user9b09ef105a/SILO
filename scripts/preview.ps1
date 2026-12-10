param(
  [ValidateRange(1,65535)]
  [int]$Port = 4000,

  [string]$BaseUrl = '/SILO',

  [switch]$NoOpen,
  [switch]$PublishedOnly,
  [switch]$Pull,
  [switch]$Rebuild,
  [switch]$CleanBuild
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
. (Join-Path $PSScriptRoot 'docker-preview-common.ps1')

Assert-SiloDocker

if ([string]::IsNullOrWhiteSpace($BaseUrl)) {
  $BaseUrl = ''
}
elseif (-not $BaseUrl.StartsWith('/')) {
  throw 'BaseUrl must be empty or start with /, for example /SILO.'
}

if ($BaseUrl.Length -gt 1) {
  $BaseUrl = $BaseUrl.TrimEnd('/')
}

$env:SILO_PREVIEW_PORT = [string]$Port
$env:SILO_PREVIEW_BASEURL = $BaseUrl
$env:SILO_LIVERELOAD_PORT = '35729'
$env:SILO_INCLUDE_DRAFTS = if ($PublishedOnly) { '0' } else { '1' }
$env:SILO_ENABLE_LIVERELOAD = '1'

$compose = Get-SiloPreviewComposeArgs -Repo $repo

if ($Pull -or $Rebuild -or $CleanBuild) {
  $buildArgs = @('build')
  if ($Pull) { $buildArgs += '--pull' }
  if ($CleanBuild) { $buildArgs += '--no-cache' }
  Invoke-SiloDockerChecked ($compose + $buildArgs + @('preview'))
}
else {
  Invoke-SiloDockerChecked ($compose + @('build','preview'))
}

Invoke-SiloDockerChecked ($compose + @('run','--rm','--no-deps','preview','bundle','exec','ruby','/opt/silo/test-ruby-runtime.rb'))
Invoke-SiloDockerChecked ($compose + @('up','-d','--remove-orphans','preview'))

$path = if ([string]::IsNullOrWhiteSpace($BaseUrl)) { '/' } else { "$BaseUrl/" }
$url = "http://127.0.0.1:$Port$path"

Write-Host 'Waiting for SILO local preview...' -ForegroundColor Cyan
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
  try {
    $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
    if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 300) {
      $ready = $true
      break
    }
  }
  catch {
    Start-Sleep -Seconds 1
  }
}

if (-not $ready) {
  Write-Host ''
  $logArgs = $compose + @('logs','--tail','120','preview')
  & docker @logArgs
  throw "SILO preview did not become ready at $url"
}

Write-Host ''
Write-Host 'SILO Docker preview is ready.' -ForegroundColor Green
Write-Host "Preview: $url" -ForegroundColor Cyan
if ($PublishedOnly) {
  Write-Host 'Published-only mode: _drafts are excluded from this preview.' -ForegroundColor DarkGray
}
else {
  Write-Host 'Draft mode: _drafts are rendered locally and remain ignored by Git.' -ForegroundColor DarkGray
}
Write-Host 'The repository is mounted read-only inside the preview container.' -ForegroundColor DarkGray
Write-Host ''
Write-Host 'Useful commands:' -ForegroundColor DarkGray
Write-Host '  .\\scripts\\preview-logs.ps1' -ForegroundColor DarkGray
Write-Host '  .\\scripts\\preview-stop.ps1' -ForegroundColor DarkGray
Write-Host '  .\\scripts\\prepublish-local.ps1' -ForegroundColor DarkGray

if (-not $NoOpen) {
  Start-Process $url
}
