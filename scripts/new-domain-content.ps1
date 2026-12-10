param(
  [Parameter(Mandatory = $true)]
  [string]$DomainId,

  [Parameter(Mandatory = $true)]
  [string]$Section,

  [Parameter(Mandatory = $true)]
  [string]$Title,

  [Parameter(Mandatory = $true)]
  [string]$Slug,

  [ValidateSet('en','fa')]
  [string]$Lang = 'en',

  [string]$Type = '',
  [string]$Nature = '',
  [string]$Summary = '',
  [string]$Body = '',
  [string]$BodyFile = '',
  [string]$SubPath = '',
  [string]$RelativePath = '',
  [string]$ContentId = '',
  [string]$ParentId = '',
  [string[]]$Related = @(),
  [string]$Series = '',
  [int]$SeriesOrder = 0,
  [string]$TranslationKey = '',
  [string[]]$Tags = @(),
  [string[]]$Media = @(),
  [switch]$Featured,
  [switch]$Publishable,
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

function Normalize-Path([string]$Value) {
  if ([string]::IsNullOrWhiteSpace($Value)) { return '' }
  $segments = @()
  foreach ($part in $Value.Trim().Replace('\','/').Split('/')) {
    if ([string]::IsNullOrWhiteSpace($part)) { continue }
    $segments += Normalize-Id $part 'path segment'
  }
  return ($segments -join '/')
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
$sectionId = Normalize-Id $Section 'Section'
$slugId = Normalize-Id $Slug 'Slug'

$defaults = @{
  article = @('post','analysis')
  project = @('project','case-study')
  note = @('note','learning')
  docs = @('post','reference')
  doc = @('post','reference')
  tip = @('note','guide')
  tips = @('note','guide')
  learning = @('note','learning')
  research = @('post','research')
  media = @('post','reference')
  version = @('post','release-note')
  versions = @('post','release-note')
  reference = @('post','reference')
  log = @('note','journal')
  logs = @('note','journal')
  experiment = @('note','experiment')
  experiments = @('note','experiment')
}

if ($defaults.ContainsKey($sectionId)) {
  if ([string]::IsNullOrWhiteSpace($Type)) { $Type = $defaults[$sectionId][0] }
  if ([string]::IsNullOrWhiteSpace($Nature)) { $Nature = $defaults[$sectionId][1] }
}
else {
  if ([string]::IsNullOrWhiteSpace($Type)) { $Type = 'post' }
  if ([string]::IsNullOrWhiteSpace($Nature)) { $Nature = 'analysis' }
}

if ([string]::IsNullOrWhiteSpace($ContentId)) {
  $ContentId = "$id-$slugId-$Lang"
}
$ContentId = Normalize-Id $ContentId 'ContentId'
if (Test-ContentIdExists $ContentId) {
  throw "Content ID already exists: $ContentId"
}

if ([string]::IsNullOrWhiteSpace($ParentId)) {
  $ParentId = "domain-$id-$Lang"
}

$rootId = "domain-$id-$Lang"
if (-not (Test-ContentIdExists $rootId)) {
  throw "Domain hub '$rootId' was not found. Create it first with new-domain.ps1."
}

$relative = Normalize-Path $RelativePath
if ($relative) {
  $path = "domains/$id/$relative"
}
else {
  $path = "domains/$id/$sectionId"
  $sub = Normalize-Path $SubPath
  if ($sub) { $path = "$path/$sub" }
  $path = "$path/$slugId"
}

$args = @{
  Type = $Type
  Title = $Title
  Lang = $Lang
  Domain = $id
  Nature = $Nature
  Slug = $slugId
  ContentId = $ContentId
  TaxonomyPath = $path
  ParentId = $ParentId
  Related = $Related
  Summary = $Summary
  Tags = $Tags
  Media = $Media
}

if ($Series) {
  $args['Series'] = $Series
  $args['SeriesOrder'] = $SeriesOrder
}
if ($TranslationKey) { $args['TranslationKey'] = $TranslationKey }
if (-not [string]::IsNullOrWhiteSpace($BodyFile)) { $args['BodyFile'] = $BodyFile }
elseif (-not [string]::IsNullOrWhiteSpace($Body)) { $args['Body'] = $Body }
if ($Featured) { $args['Featured'] = $true }
if (-not $Publishable) { $args['Draft'] = $true }
if ($Open) { $args['Open'] = $true }

& (Join-Path $PSScriptRoot 'new-content.ps1') @args
& (Join-Path $PSScriptRoot 'check.ps1')

if ($Preview) {
  & (Join-Path $PSScriptRoot 'preview.ps1')
}

Write-Host ''
if ($Publishable) {
  Write-Host 'Domain content created under _posts locally. It is NOT public until reviewed publishing crosses PUBLISH.' -ForegroundColor Green
}
else {
  Write-Host 'Domain content created as a local-only draft.' -ForegroundColor Green
}
Write-Host "Domain: $id | Path: $path | Parent: $ParentId" -ForegroundColor DarkGray
