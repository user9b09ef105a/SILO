param(
  [Parameter(Mandatory=$true)][string]$Pack,
  [switch]$NoSafetyBackup
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'data-common.ps1')
$repo = Get-SiloRepoRoot
$manifest = Import-SiloDataPackInternal -Repo $repo -Pack $Pack -NoSafetyBackup:$NoSafetyBackup
Write-Host "Imported SILO data pack created $($manifest.created_utc)." -ForegroundColor Green
& (Join-Path $PSScriptRoot 'check.ps1')
