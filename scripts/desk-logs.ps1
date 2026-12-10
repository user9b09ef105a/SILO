param([ValidateRange(1,1000)][int]$Tail = 160)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
. (Join-Path $PSScriptRoot 'docker-preview-common.ps1')
Assert-SiloDocker
$compose = Get-SiloPreviewComposeArgs -Repo $repo
& docker @($compose + @('logs','--tail',[string]$Tail,'desk','desk-worker','desk-beat','redis'))
if ($LASTEXITCODE -ne 0) { throw 'Could not read SILO Desk logs.' }
