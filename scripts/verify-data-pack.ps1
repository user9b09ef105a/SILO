param([Parameter(Mandatory=$true)][string]$Pack)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'data-common.ps1')
$repo = Get-SiloRepoRoot
Ensure-SiloLocalWorkspace -Repo $repo
$temp = Join-Path $repo ('.silo\tmp\verify-' + [guid]::NewGuid().ToString('N'))
try {
  Expand-SiloZipSafe -ZipPath $Pack -Destination $temp
  $packRoot = Join-Path $temp 'silo-data-pack-v1'
  if (-not (Test-Path -LiteralPath $packRoot)) { throw 'Expected silo-data-pack-v1 root folder was not found.' }
  $manifest = Test-SiloDataPackFolder -PackRoot $packRoot
  Write-Host 'SILO data pack verified.' -ForegroundColor Green
  Write-Host ("Created:  {0}" -f $manifest.created_utc) -ForegroundColor DarkGray
  Write-Host ("Version:  {0}" -f $manifest.silo_version) -ForegroundColor DarkGray
  Write-Host ("Purpose:  {0}" -f $manifest.purpose) -ForegroundColor DarkGray
}
finally {
  if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
