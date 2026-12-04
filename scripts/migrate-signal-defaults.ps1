# Replace only the untouched v1.44 factory catalog; never overwrite user content.
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$catalog = Join-Path $repo 'assets/media/space/catalog.json'
$legacy = Join-Path $PSScriptRoot 'defaults/legacy-space-1.44.json'
$factory = Join-Path $repo 'assets/js/space-defaults.json'
if (-not (Test-Path -LiteralPath $catalog -PathType Leaf)) { throw 'Catalog missing. Use Desk to initialize Signal.' }
foreach ($path in @($catalog,$legacy,$factory)) {
  if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unsafe catalog path.' }
}
$before = (Get-Content -LiteralPath $catalog -Raw -Encoding UTF8 | ConvertFrom-Json | ConvertTo-Json -Depth 30 -Compress)
$old = (Get-Content -LiteralPath $legacy -Raw -Encoding UTF8 | ConvertFrom-Json | ConvertTo-Json -Depth 30 -Compress)
$new = (Get-Content -LiteralPath $factory -Raw -Encoding UTF8 | ConvertFrom-Json | ConvertTo-Json -Depth 30 -Compress)
if ($before -ceq $new) { Write-Host 'Signal factory defaults already installed.'; return }
if ($before -cne $old) { Write-Warning 'Custom catalog preserved. Reorganize channels manually in Desk Signal Studio; existing posts and links are retained.'; return }
& (Join-Path $PSScriptRoot 'backup-data.ps1')
Copy-Item -LiteralPath $factory -Destination $catalog -Force
Write-Host 'Signal professional factory catalog installed locally. Review and publish through Execute.' -ForegroundColor Green
