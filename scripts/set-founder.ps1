param(
  [Parameter(Mandatory=$true)][string]$Name,
  [string]$CopyrightHolder = ''
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$Name = $Name.Trim()
if ([string]::IsNullOrWhiteSpace($CopyrightHolder)) { $CopyrightHolder = $Name }
$CopyrightHolder = $CopyrightHolder.Trim()
foreach ($value in @($Name, $CopyrightHolder)) {
  if ([string]::IsNullOrWhiteSpace($value) -or $value -match '[\r\n\x00-\x1f]|FOUNDER_NAME_REQUIRED|YOUR REAL PUBLIC NAME' -or $value.Length -gt 200) { throw 'Enter a real single-line public identity.' }
}
$utf8 = New-Object System.Text.UTF8Encoding($false)
$identity = [ordered]@{ founder = $Name; copyright_holder = $CopyrightHolder; year = 2026 }
[IO.File]::WriteAllText((Join-Path $root '_data/legal.json'), (($identity | ConvertTo-Json) + "`n"), $utf8)
[IO.File]::WriteAllText((Join-Path $root 'NOTICE'), "Required Notice: SILO was founded and originally created by $Name. Copyright 2026 $CopyrightHolder.`n", $utf8)
& (Join-Path $PSScriptRoot 'check-founder.ps1')
Write-Host 'Founder identity and required distribution notice configured.' -ForegroundColor Green
