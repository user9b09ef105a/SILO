$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot

function Read-Field([string]$Text, [string]$Name) {
  $m = [regex]::Match($Text, "(?m)^" + [regex]::Escape($Name) + ":\s*(?:`"([^`"]*)`"|([^\r\n]+))\s*$")
  if (-not $m.Success) { return '' }
  if ($m.Groups[1].Success) { return $m.Groups[1].Value.Trim() }
  return $m.Groups[2].Value.Trim()
}

$rows = @()
foreach ($pair in @(@('_posts','publishable-local'), @('_drafts','draft-local'))) {
  $folder = Join-Path $repo $pair[0]
  if (-not (Test-Path -LiteralPath $folder)) { continue }
  foreach ($file in Get-ChildItem -LiteralPath $folder -Filter '*.md' -File -ErrorAction SilentlyContinue) {
    $text = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
    if ((Read-Field $text 'kind') -eq 'domain') {
      $rows += [pscustomobject]@{
        State = $pair[1]
        Lang = Read-Field $text 'lang'
        Domain = Read-Field $text 'domain'
        ContentId = Read-Field $text 'content_id'
        Title = Read-Field $text 'title'
        Path = Read-Field $text 'taxonomy_path'
      }
    }
  }
}

if ($rows.Count -eq 0) {
  Write-Host 'No domain hubs found yet.' -ForegroundColor Yellow
  return
}
$rows | Sort-Object Domain, Lang | Format-Table -AutoSize
