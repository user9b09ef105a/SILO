param([string]$Destination = '')
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'data-common.ps1')
$repo = Get-SiloRepoRoot
Ensure-SiloLocalWorkspace -Repo $repo
if ([string]::IsNullOrWhiteSpace($Destination)) {
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
  $Destination = Join-Path $repo ".silo\backups\SILO_Data_Backup_$stamp.zip"
}
$pack = New-SiloDataPack -Repo $repo -Destination $Destination -Purpose 'backup'
Write-Host "Backup created: $pack" -ForegroundColor Green
