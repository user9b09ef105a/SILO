param([string]$Destination = '')
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'data-common.ps1')
$repo = Get-SiloRepoRoot
Ensure-SiloLocalWorkspace -Repo $repo
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
if ([string]::IsNullOrWhiteSpace($Destination)) {
  $Destination = Join-Path $repo ".silo\exports\SILO_Clean_Source_$stamp.zip"
}
$destinationFull = [IO.Path]::GetFullPath($Destination)
$parent = Split-Path -Parent $destinationFull
if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
$temp = Join-Path $repo ('.silo\tmp\source-' + [guid]::NewGuid().ToString('N'))
$tree = Join-Path $temp 'silo-main'
try {
  New-SiloCleanSourceTree -Repo $repo -DestinationRoot $tree
  if (Test-Path -LiteralPath $destinationFull) { throw 'Destination ZIP already exists. Choose a new filename.' }
  [IO.Compression.ZipFile]::CreateFromDirectory($tree, $destinationFull, [IO.Compression.CompressionLevel]::Optimal, $true)
  Write-Host "Clean empty-content source created: $destinationFull" -ForegroundColor Green
  Write-Host 'Real posts, drafts, media, profile, Git metadata, secrets, and .silo backups are excluded.' -ForegroundColor DarkGray
}
finally {
  if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
