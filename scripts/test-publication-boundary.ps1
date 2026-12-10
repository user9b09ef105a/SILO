$ErrorActionPreference = 'Stop'
$root = Join-Path ([IO.Path]::GetTempPath()) ('silo-boundary-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $root | Out-Null
try {
  & git -C $root init -q
  if ($LASTEXITCODE -ne 0) { throw 'Git init failed.' }
  Set-Content -LiteralPath (Join-Path $root '.gitignore') -Value '.silo/' -Encoding ASCII
  Set-Content -LiteralPath (Join-Path $root 'index.md') -Value 'public' -Encoding ASCII
  & git -C $root add .
  if ($LASTEXITCODE -ne 0) { throw 'Git add failed.' }
  & (Join-Path $PSScriptRoot 'assert-public-index.ps1') -Repo $root
  New-Item -ItemType Directory -Path (Join-Path $root '.silo') | Out-Null
  Set-Content -LiteralPath (Join-Path $root '.silo/fixture.txt') -Value 'private fixture' -Encoding ASCII
  & git -C $root add -f .silo/fixture.txt
  if ($LASTEXITCODE -ne 0) { throw 'Fixture staging failed.' }
  $rejected = $false
  try { & (Join-Path $PSScriptRoot 'assert-public-index.ps1') -Repo $root } catch { $rejected = $_.Exception.Message -match 'Ignored files|Private/runtime' }
  if (-not $rejected) { throw 'Force-added private file was not blocked.' }
  & git -C $root rm --cached -f .silo/fixture.txt | Out-Null
  & (Join-Path $PSScriptRoot 'assert-public-index.ps1') -Repo $root
  if (-not (Test-Path -LiteralPath (Join-Path $root '.silo/fixture.txt'))) { throw 'Local private file was lost.' }
  Write-Host 'Publication boundary regression passed.'
} finally { Remove-Item -LiteralPath $root -Recurse -Force }
