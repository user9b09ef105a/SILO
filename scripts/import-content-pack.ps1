param(
  [Parameter(Mandatory = $true)]
  [string]$Manifest,

  [switch]$Review,
  [string]$Message = '',

  [ValidateSet('auto','author','published','none')]
  [string]$PreviewMode = 'auto',

  [switch]$NoOpen
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$manifestPath = (Resolve-Path -LiteralPath $Manifest).Path
$packRoot = Split-Path -Parent $manifestPath

function Resolve-PackPath {
  param([AllowNull()][string]$Value)
  if ([string]::IsNullOrWhiteSpace($Value)) { return '' }
  if ([IO.Path]::IsPathRooted($Value)) { return $Value }
  return (Join-Path $packRoot $Value)
}

$data = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
if ($null -eq $data.entries -or @($data.entries).Count -eq 0) {
  throw 'Content pack manifest contains no entries.'
}

Write-Host ("Importing SILO content pack: {0}" -f ($data.name | ForEach-Object { $_ })) -ForegroundColor Cyan
Write-Host ("Entries: {0}" -f @($data.entries).Count) -ForegroundColor DarkGray

foreach ($entry in @($data.entries)) {
  if ([string]::IsNullOrWhiteSpace([string]$entry.type)) { throw 'Every entry requires type.' }
  if ([string]::IsNullOrWhiteSpace([string]$entry.title)) { throw 'Every entry requires title.' }

  $args = @{
    Type = [string]$entry.type
    Title = [string]$entry.title
  }

  foreach ($pair in @(
    @('lang','Lang'),
    @('domain','Domain'),
    @('nature','Nature'),
    @('media_type','MediaType'),
    @('slug','Slug'),
    @('content_id','ContentId'),
    @('taxonomy_path','TaxonomyPath'),
    @('parent_id','ParentId'),
    @('series','Series'),
    @('translation_key','TranslationKey'),
    @('summary','Summary'),
    @('body','Body')
  )) {
    $sourceName = $pair[0]
    $targetName = $pair[1]
    $value = $entry.$sourceName
    if ($null -ne $value -and -not [string]::IsNullOrWhiteSpace([string]$value)) {
      $args[$targetName] = [string]$value
    }
  }

  if ($null -ne $entry.series_order) { $args['SeriesOrder'] = [int]$entry.series_order }
  if ($entry.featured -eq $true) { $args['Featured'] = $true }
  if ($entry.draft -eq $true) { $args['Draft'] = $true }
  if ($entry.open -eq $true) { $args['Open'] = $true }

  if ($null -ne $entry.tags) { $args['Tags'] = @($entry.tags | ForEach-Object { [string]$_ }) }
  if ($null -ne $entry.related) { $args['Related'] = @($entry.related | ForEach-Object { [string]$_ }) }

  if (-not [string]::IsNullOrWhiteSpace([string]$entry.body_file)) {
    $args['BodyFile'] = Resolve-PackPath ([string]$entry.body_file)
  }

  if ($null -ne $entry.media) {
    $resolvedMedia = @()
    foreach ($media in @($entry.media)) {
      $value = [string]$media
      if ($value -match '^(?i:https?:)?//') {
        $resolvedMedia += $value
      }
      else {
        $resolvedMedia += Resolve-PackPath $value
      }
    }
    $args['Media'] = $resolvedMedia
  }

  & (Join-Path $PSScriptRoot 'new-content.ps1') @args
}

& (Join-Path $PSScriptRoot 'check.ps1')

if ($Review) {
  if ([string]::IsNullOrWhiteSpace($Message)) {
    $Message = if ($data.name) { "content: publish $($data.name)" } else { 'content: publish content pack' }
  }

  $reviewArgs = @{ Message = $Message }
  if ($NoOpen) { $reviewArgs['NoOpen'] = $true }
  & (Join-Path $PSScriptRoot 'review-publish.ps1') @reviewArgs
}
else {
  $hasDrafts = @($data.entries | Where-Object { $_.draft -eq $true }).Count -gt 0
  $mode = $PreviewMode
  if ($mode -eq 'auto') {
    $mode = if ($hasDrafts) { 'author' } else { 'published' }
  }

  if ($mode -ne 'none') {
    $previewArgs = @{}
    if ($mode -eq 'published') { $previewArgs['PublishedOnly'] = $true }
    if ($NoOpen) { $previewArgs['NoOpen'] = $true }
    & (Join-Path $PSScriptRoot 'preview.ps1') @previewArgs
  }

  Write-Host ''
  Write-Host 'Content pack is local only. Review it, edit freely, then run review-publish.ps1 when ready.' -ForegroundColor Green
  if ($hasDrafts -and $mode -eq 'author') {
    Write-Host 'Author preview includes local _drafts from this pack.' -ForegroundColor DarkGray
  }
}
