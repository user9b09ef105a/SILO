param(
  [ValidateRange(1,5000)]
  [int]$Tail = 150
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
. (Join-Path $PSScriptRoot 'docker-preview-common.ps1')

Assert-SiloDocker
$compose = Get-SiloPreviewComposeArgs -Repo $repo
$logArgs = $compose + @('logs','--follow','--tail',[string]$Tail,'preview')
& docker @logArgs
if ($LASTEXITCODE -ne 0) {
  throw 'Could not follow SILO preview logs.'
}
