param(
  [Parameter(Mandatory = $true)]
  [string]$DomainId
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot

function Normalize-Id([string]$Value) {
  $v = $Value.Trim().ToLowerInvariant()
  $v = $v -replace '[^a-z0-9-]+','-' -replace '-+','-' -replace '^-|-$',''
  if ([string]::IsNullOrWhiteSpace($v)) { throw 'Invalid DomainId.' }
  return $v
}

function Read-Field([string]$Text, [string]$Name) {
  $m = [regex]::Match($Text, "(?m)^" + [regex]::Escape($Name) + ":\s*(?:`"([^`"]*)`"|([^\r\n]+))\s*$")
  if (-not $m.Success) { return '' }
  if ($m.Groups[1].Success) { return $m.Groups[1].Value.Trim() }
  return $m.Groups[2].Value.Trim()
}

$id = Normalize-Id $DomainId
$rows = @()

foreach ($pair in @(@('_posts','publishable-local'), @('_drafts','draft-local'))) {
  $folder = Join-Path $repo $pair[0]
  if (-not (Test-Path -LiteralPath $folder)) { continue }

  foreach ($file in Get-ChildItem -LiteralPath $folder -Filter '*.md' -File -ErrorAction SilentlyContinue) {
    $text = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
    $domain = Read-Field $text 'domain'
    $path = Read-Field $text 'taxonomy_path'

    if ($domain -eq $id -or $path -eq "domains/$id" -or $path -like "domains/$id/*") {
      $rows += [pscustomobject]@{
        State = $pair[1]
        Lang = Read-Field $text 'lang'
        Kind = Read-Field $text 'kind'
        Nature = Read-Field $text 'nature'
        ContentId = Read-Field $text 'content_id'
        Parent = Read-Field $text 'parent_id'
        Path = $path
        Title = Read-Field $text 'title'
        File = $file.FullName.Substring($repo.Length).TrimStart('\','/')
      }
    }
  }
}

if ($rows.Count -eq 0) {
  Write-Host "No SILO content found for domain '$id'." -ForegroundColor Yellow
  return
}

Write-Host "SILO domain: $id" -ForegroundColor Cyan
Write-Host ("Entries: {0}" -f $rows.Count) -ForegroundColor DarkGray
Write-Host ''
$rows | Sort-Object Path, Lang, State, Title | Format-Table -AutoSize
