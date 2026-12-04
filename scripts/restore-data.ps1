param(
  [string]$Backup = '',
  [switch]$NoSafetyBackup
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'data-common.ps1')
$repo = Get-SiloRepoRoot
Ensure-SiloLocalWorkspace -Repo $repo
if ([string]::IsNullOrWhiteSpace($Backup)) {
  $latest = Get-ChildItem -LiteralPath (Join-Path $repo '.silo\backups') -Filter 'SILO_Data_*.zip' -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($null -eq $latest) { throw 'No SILO data backup exists yet.' }
  $Backup = $latest.FullName
}
$manifest = Import-SiloDataPackInternal -Repo $repo -Pack $Backup -NoSafetyBackup:$NoSafetyBackup
Write-Host "Restored SILO data from: $Backup" -ForegroundColor Green
Write-Host "Original pack version: $($manifest.silo_version)" -ForegroundColor DarkGray
& (Join-Path $PSScriptRoot 'check.ps1')
