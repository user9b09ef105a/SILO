param([switch]$StopPreview)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
. (Join-Path $PSScriptRoot 'docker-preview-common.ps1')
Assert-SiloDocker

Stop-SiloDeskAgent -Repo $repo

$compose = Get-SiloPreviewComposeArgs -Repo $repo
if ($StopPreview) {
  Invoke-SiloDockerChecked ($compose + @('down','--remove-orphans'))
  Write-Host 'SILO Desk and preview stopped.' -ForegroundColor Green
}
else {
  Invoke-SiloDockerChecked ($compose + @('stop','desk','desk-worker','desk-beat','redis','release-preview'))
  Write-Host 'SILO Desk stopped. Jekyll preview was left running.' -ForegroundColor Green
}
