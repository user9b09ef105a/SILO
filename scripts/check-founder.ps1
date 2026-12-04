$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$identity = Get-Content -LiteralPath (Join-Path $root '_data/legal.json') -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($value in @($identity.founder, $identity.copyright_holder)) {
  if ([string]::IsNullOrWhiteSpace($value) -or $value -match 'FOUNDER_NAME_REQUIRED|YOUR REAL PUBLIC NAME|[\r\n\x00-\x1f]') { throw 'Configure your public founder identity using scripts/set-founder.ps1 before publishing.' }
}
if ($identity.year -ne 2026) { throw 'Unexpected original copyright year.' }
$expected = "Required Notice: SILO was founded and originally created by $($identity.founder). Copyright 2026 $($identity.copyright_holder)."
$actual = (Get-Content -LiteralPath (Join-Path $root 'NOTICE') -Raw -Encoding UTF8).Trim()
if ($actual -cne $expected) { throw 'NOTICE and legal identity differ. Review and run scripts/set-founder.ps1.' }
