param(
  [Parameter(Mandatory = $true)]
  [string]$DomainId,

  [Parameter(Mandatory = $true)]
  [string]$Title,

  [ValidateSet('en','fa')]
  [string]$Lang = 'en',

  [string]$Summary = '',
  [string]$Body = '',
  [string]$BodyFile = '',
  [string]$Slug = '',
  [string]$ContentId = '',
  [string]$TranslationKey = '',
  [string[]]$Tags = @(),
  [string[]]$Media = @(),
  [switch]$Featured,
  [switch]$Draft,
  [switch]$Open,
  [switch]$Preview
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot

function Normalize-Id([string]$Value, [string]$Field) {
  $v = $Value.Trim().ToLowerInvariant()
  $v = $v -replace '[^a-z0-9-]+','-' -replace '-+','-' -replace '^-|-$',''
  if ([string]::IsNullOrWhiteSpace($v)) {
    throw "$Field could not be normalized. Use ASCII letters, numbers, and hyphens."
  }
  return $v
}

function Test-ContentIdExists([string]$Id) {
  foreach ($folderName in @('_posts','_drafts')) {
    $folder = Join-Path $repo $folderName
    if (-not (Test-Path -LiteralPath $folder)) { continue }
    foreach ($file in Get-ChildItem -LiteralPath $folder -Filter '*.md' -File -ErrorAction SilentlyContinue) {
      $text = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
      if ($text -match ("(?m)^content_id:\s*`"" + [regex]::Escape($Id) + "`"\s*$")) {
        return $true
      }
    }
  }
  return $false
}

$id = Normalize-Id $DomainId 'DomainId'
if ([string]::IsNullOrWhiteSpace($Slug)) {
  $Slug = if ($Lang -eq 'fa') { "fa-$id" } else { $id }
}
if ([string]::IsNullOrWhiteSpace($ContentId)) {
  $ContentId = "domain-$id-$Lang"
}
$ContentId = Normalize-Id $ContentId 'ContentId'
if ([string]::IsNullOrWhiteSpace($TranslationKey)) {
  $TranslationKey = "domain-$id"
}

if (Test-ContentIdExists $ContentId) {
  throw "Domain root content_id already exists: $ContentId"
}

$args = @{
  Type = 'domain'
  Title = $Title
  Lang = $Lang
  Domain = $id
  Nature = 'hub'
  Slug = $Slug
  ContentId = $ContentId
  TaxonomyPath = "domains/$id"
  TranslationKey = $TranslationKey
  Summary = $Summary
  Tags = $Tags
  Media = $Media
}

if (-not [string]::IsNullOrWhiteSpace($BodyFile)) { $args['BodyFile'] = $BodyFile }
elseif (-not [string]::IsNullOrWhiteSpace($Body)) { $args['Body'] = $Body }

if ($Featured) { $args['Featured'] = $true }
if ($Draft) { $args['Draft'] = $true }
if ($Open) { $args['Open'] = $true }

& (Join-Path $PSScriptRoot 'new-content.ps1') @args
& (Join-Path $PSScriptRoot 'check.ps1')

if ($Preview) {
  $previewArgs = @{}
  & (Join-Path $PSScriptRoot 'preview.ps1') @previewArgs
}

Write-Host ''
Write-Host "Domain hub ready locally: $id ($Lang)" -ForegroundColor Green
Write-Host "Content ID: $ContentId" -ForegroundColor DarkGray
Write-Host "Knowledge root: domains/$id" -ForegroundColor DarkGray
if ($Draft) {
  Write-Host 'The domain root is a local-only draft.' -ForegroundColor DarkGray
}
else {
  Write-Host 'The domain root is publishable-local only; it is not public until reviewed publishing crosses PUBLISH.' -ForegroundColor DarkGray
}
