param([string]$Destination = '')
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'data-common.ps1')
$repo = Get-SiloRepoRoot
Ensure-SiloLocalWorkspace -Repo $repo
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
if ([string]::IsNullOrWhiteSpace($Destination)) {
  $Destination = Join-Path (Split-Path -Parent $repo) "silo-upgrade-$stamp"
}
$destinationFull = [IO.Path]::GetFullPath($Destination)
[void](New-SiloDataPack -Repo $repo -Destination (Join-Path $repo ".silo\backups\SILO_Data_PreUpgrade_$stamp.zip") -Purpose 'pre-upgrade')
New-SiloCleanSourceTree -Repo $repo -DestinationRoot $destinationFull
$marker = [ordered]@{
  schema = 'silo-upgrade-workspace/v1'
  created_utc = [DateTime]::UtcNow.ToString('o')
  origin_repo = [IO.Path]::GetFullPath($repo)
  origin_version = Get-SiloVersion -Repo $repo
}
[IO.File]::WriteAllText((Join-Path $destinationFull '.silo-workspace.json'), ($marker | ConvertTo-Json -Depth 4), (New-Object Text.UTF8Encoding($false)))
Write-Host "Upgrade workspace created: $destinationFull" -ForegroundColor Green
Write-Host 'It contains source and empty content folders only. Your live real data remains untouched.' -ForegroundColor DarkGray
