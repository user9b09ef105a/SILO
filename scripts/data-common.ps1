$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Get-SiloRepoRoot {
  return (Split-Path -Parent $PSScriptRoot)
}

function Get-SiloVersion {
  param([string]$Repo)
  $versionFile = Join-Path $Repo 'silo.version.json'
  if (-not (Test-Path -LiteralPath $versionFile -PathType Leaf)) { return 'unknown' }
  try {
    $obj = Get-Content -LiteralPath $versionFile -Raw | ConvertFrom-Json
    return [string]$obj.version
  }
  catch { return 'unknown' }
}

function Ensure-SiloLocalWorkspace {
  param([string]$Repo)
  foreach ($name in @('.silo', '.silo\backups', '.silo\exports', '.silo\tmp', '.silo\source-backups')) {
    $path = Join-Path $Repo $name
    if (-not (Test-Path -LiteralPath $path)) {
      New-Item -ItemType Directory -Path $path -Force | Out-Null
    }
  }
}

function Copy-SiloTree {
  param(
    [Parameter(Mandatory=$true)][string]$Source,
    [Parameter(Mandatory=$true)][string]$Destination,
    [string[]]$ExcludeNames = @()
  )
  if (-not (Test-Path -LiteralPath $Source)) { return }
  if (-not (Test-Path -LiteralPath $Destination)) {
    New-Item -ItemType Directory -Path $Destination -Force | Out-Null
  }
  Get-ChildItem -LiteralPath $Source -Force | ForEach-Object {
    if ($ExcludeNames -notcontains $_.Name) {
      $dest = Join-Path $Destination $_.Name
      if ($_.PSIsContainer) {
        Copy-Item -LiteralPath $_.FullName -Destination $dest -Recurse -Force
      }
      else {
        Copy-Item -LiteralPath $_.FullName -Destination $dest -Force
      }
    }
  }
}

function Get-SiloRelativePath {
  param([string]$Root, [string]$FullName)
  $rootFull = [IO.Path]::GetFullPath($Root).TrimEnd([char[]]'\/') + [IO.Path]::DirectorySeparatorChar
  $fileFull = [IO.Path]::GetFullPath($FullName)
  if (-not $fileFull.StartsWith($rootFull, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Path is outside root: $FullName"
  }
  return $fileFull.Substring($rootFull.Length).Replace('\','/')
}

function Get-SiloDataStats {
  param([string]$Repo)
  $posts = @(Get-ChildItem -LiteralPath (Join-Path $Repo '_posts') -Filter '*.md' -File -ErrorAction SilentlyContinue)
  $drafts = @(Get-ChildItem -LiteralPath (Join-Path $Repo '_drafts') -Filter '*.md' -File -ErrorAction SilentlyContinue)
  $media = @(Get-ChildItem -LiteralPath (Join-Path $Repo 'assets\media') -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne 'silo-social-card.jpg' })
  $mediaBytes = ($media | Measure-Object Length -Sum).Sum
  if ($null -eq $mediaBytes) { $mediaBytes = 0 }
  return [ordered]@{
    posts = $posts.Count
    drafts = $drafts.Count
    media_files = $media.Count
    media_bytes = [int64]$mediaBytes
    profile_present = (Test-Path -LiteralPath (Join-Path $Repo '_data\profile.json') -PathType Leaf)
  }
}

function Copy-SiloDataToFolder {
  param(
    [Parameter(Mandatory=$true)][string]$Repo,
    [Parameter(Mandatory=$true)][string]$DataRoot,
    [switch]$ExcludeDrafts,
    [switch]$ExcludeProfile
  )
  New-Item -ItemType Directory -Path $DataRoot -Force | Out-Null
  Copy-SiloTree -Source (Join-Path $Repo '_posts') -Destination (Join-Path $DataRoot '_posts')
  if (-not $ExcludeDrafts) {
    Copy-SiloTree -Source (Join-Path $Repo '_drafts') -Destination (Join-Path $DataRoot '_drafts')
  }
  Copy-SiloTree -Source (Join-Path $Repo 'assets\media') -Destination (Join-Path $DataRoot 'assets\media') -ExcludeNames @('silo-social-card.jpg')
  if (-not $ExcludeProfile) {
    foreach ($name in @('profile.json','public_access.json')) {
      $profile = Join-Path $Repo ('_data\' + $name)
      if (Test-Path -LiteralPath $profile -PathType Leaf) {
        $profileDest = Join-Path $DataRoot ('_data\' + $name)
        New-Item -ItemType Directory -Path (Split-Path -Parent $profileDest) -Force | Out-Null
        Copy-Item -LiteralPath $profile -Destination $profileDest -Force
      }
    }
  }
}

function Write-SiloChecksums {
  param([string]$PackRoot)
  $lines = @()
  $files = @(Get-ChildItem -LiteralPath $PackRoot -Recurse -File | Where-Object { $_.Name -ne 'checksums.sha256' } | Sort-Object FullName)
  foreach ($file in $files) {
    $relative = Get-SiloRelativePath -Root $PackRoot -FullName $file.FullName
    $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    $lines += "$hash *$relative"
  }
  [IO.File]::WriteAllLines((Join-Path $PackRoot 'checksums.sha256'), $lines, (New-Object Text.UTF8Encoding($false)))
}

function New-SiloDataPack {
  param(
    [Parameter(Mandatory=$true)][string]$Repo,
    [Parameter(Mandatory=$true)][string]$Destination,
    [switch]$ExcludeDrafts,
    [switch]$ExcludeProfile,
    [string]$Purpose = 'export'
  )
  Ensure-SiloLocalWorkspace -Repo $Repo
  $destinationFull = [IO.Path]::GetFullPath($Destination)
  $destinationDir = Split-Path -Parent $destinationFull
  if (-not (Test-Path -LiteralPath $destinationDir)) {
    New-Item -ItemType Directory -Path $destinationDir -Force | Out-Null
  }
  $tempRoot = Join-Path $Repo ('.silo\tmp\pack-' + [guid]::NewGuid().ToString('N'))
  $packRoot = Join-Path $tempRoot 'silo-data-pack-v1'
  New-Item -ItemType Directory -Path $packRoot -Force | Out-Null
  try {
    $dataRoot = Join-Path $packRoot 'data'
    Copy-SiloDataToFolder -Repo $Repo -DataRoot $dataRoot -ExcludeDrafts:$ExcludeDrafts -ExcludeProfile:$ExcludeProfile
    $stats = Get-SiloDataStats -Repo $Repo
    $manifest = [ordered]@{
      schema = 'silo-data-pack/v1'
      created_utc = [DateTime]::UtcNow.ToString('o')
      purpose = $Purpose
      silo_version = (Get-SiloVersion -Repo $Repo)
      includes = [ordered]@{
        posts = $true
        drafts = (-not $ExcludeDrafts)
        media = $true
        profile = (-not $ExcludeProfile)
      }
      stats = $stats
    }
    $json = $manifest | ConvertTo-Json -Depth 8
    [IO.File]::WriteAllText((Join-Path $packRoot 'manifest.json'), $json, (New-Object Text.UTF8Encoding($false)))
    Write-SiloChecksums -PackRoot $packRoot
    if (Test-Path -LiteralPath $destinationFull) { Remove-Item -LiteralPath $destinationFull -Force }
    [IO.Compression.ZipFile]::CreateFromDirectory($packRoot, $destinationFull, [IO.Compression.CompressionLevel]::Optimal, $true)
    return $destinationFull
  }
  finally {
    if (Test-Path -LiteralPath $tempRoot) { Remove-Item -LiteralPath $tempRoot -Recurse -Force }
  }
}

function Expand-SiloZipSafe {
  param([string]$ZipPath, [string]$Destination)
  if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) { throw "Pack not found: $ZipPath" }
  if (Test-Path -LiteralPath $Destination) { Remove-Item -LiteralPath $Destination -Recurse -Force }
  New-Item -ItemType Directory -Path $Destination -Force | Out-Null
  $destFull = [IO.Path]::GetFullPath($Destination).TrimEnd([char[]]'\/') + [IO.Path]::DirectorySeparatorChar
  $archive = [IO.Compression.ZipFile]::OpenRead([IO.Path]::GetFullPath($ZipPath))
  try {
    foreach ($entry in $archive.Entries) {
      $candidate = Join-Path $Destination $entry.FullName
      $target = [IO.Path]::GetFullPath($candidate)
      if (-not $target.StartsWith($destFull, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Unsafe path in ZIP: $($entry.FullName)"
      }
      if ([string]::IsNullOrEmpty($entry.Name)) {
        New-Item -ItemType Directory -Path $target -Force | Out-Null
        continue
      }
      $parent = Split-Path -Parent $target
      if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
      $input = $entry.Open()
      $output = [IO.File]::Open($target, [IO.FileMode]::Create, [IO.FileAccess]::Write, [IO.FileShare]::None)
      try { $input.CopyTo($output) }
      finally { $output.Dispose(); $input.Dispose() }
    }
  }
  finally { $archive.Dispose() }
}

function Test-SiloDataPackFolder {
  param([string]$PackRoot)
  $manifestPath = Join-Path $PackRoot 'manifest.json'
  $checksumsPath = Join-Path $PackRoot 'checksums.sha256'
  if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) { throw 'Data pack is missing manifest.json.' }
  if (-not (Test-Path -LiteralPath $checksumsPath -PathType Leaf)) { throw 'Data pack is missing checksums.sha256.' }
  $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
  if ([string]$manifest.schema -ne 'silo-data-pack/v1') { throw "Unsupported data pack schema: $($manifest.schema)" }
  $lines = @(Get-Content -LiteralPath $checksumsPath | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
  $listed = @{}
  $packFull = [IO.Path]::GetFullPath($PackRoot).TrimEnd([char[]]'\/') + [IO.Path]::DirectorySeparatorChar
  foreach ($line in $lines) {
    if ($line -notmatch '^([A-Fa-f0-9]{64})\s+\*(.+)$') { throw "Invalid checksum line: $line" }
    $expected = $Matches[1].ToLowerInvariant()
    $relative = $Matches[2]
    $full = [IO.Path]::GetFullPath((Join-Path $PackRoot $relative))
    if (-not $full.StartsWith($packFull, [StringComparison]::OrdinalIgnoreCase)) { throw "Unsafe checksum path: $relative" }
    if (-not (Test-Path -LiteralPath $full -PathType Leaf)) { throw "Data pack file missing: $relative" }
    $actual = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $expected) { throw "Checksum mismatch: $relative" }
    $listed[$relative.Replace('\','/').ToLowerInvariant()] = $true
  }
  $actualFiles = @(Get-ChildItem -LiteralPath $PackRoot -Recurse -File | Where-Object { $_.Name -ne 'checksums.sha256' })
  foreach ($file in $actualFiles) {
    $relative = (Get-SiloRelativePath -Root $PackRoot -FullName $file.FullName).ToLowerInvariant()
    if (-not $listed.ContainsKey($relative)) { throw "Unverified extra file in data pack: $relative" }
  }
  return $manifest
}

function Clear-SiloLiveData {
  param([string]$Repo, [switch]$PreserveDrafts, [switch]$PreserveProfile)
  $posts = Join-Path $Repo '_posts'
  if (Test-Path -LiteralPath $posts) { Remove-Item -LiteralPath $posts -Recurse -Force }
  New-Item -ItemType Directory -Path $posts -Force | Out-Null

  if (-not $PreserveDrafts) {
    $drafts = Join-Path $Repo '_drafts'
    if (Test-Path -LiteralPath $drafts) { Remove-Item -LiteralPath $drafts -Recurse -Force }
    New-Item -ItemType Directory -Path $drafts -Force | Out-Null
    New-Item -ItemType File -Path (Join-Path $drafts '.gitkeep') -Force | Out-Null
  }

  $media = Join-Path $Repo 'assets\media'
  if (Test-Path -LiteralPath $media) { Remove-Item -LiteralPath $media -Recurse -Force }
  New-Item -ItemType Directory -Path $media -Force | Out-Null
  New-Item -ItemType File -Path (Join-Path $media '.gitkeep') -Force | Out-Null

  if (-not $PreserveProfile) {
    $profile = Join-Path $Repo '_data\profile.json'
    if (Test-Path -LiteralPath $profile) { Remove-Item -LiteralPath $profile -Force }
  }
}

function Import-SiloDataPackInternal {
  param(
    [Parameter(Mandatory=$true)][string]$Repo,
    [Parameter(Mandatory=$true)][string]$Pack,
    [switch]$NoSafetyBackup
  )
  Ensure-SiloLocalWorkspace -Repo $Repo
  $temp = Join-Path $Repo ('.silo\tmp\import-' + [guid]::NewGuid().ToString('N'))
  try {
    Expand-SiloZipSafe -ZipPath $Pack -Destination $temp
    $packRoot = Join-Path $temp 'silo-data-pack-v1'
    if (-not (Test-Path -LiteralPath $packRoot)) {
      $dirs = @(Get-ChildItem -LiteralPath $temp -Directory)
      if ($dirs.Count -eq 1) { $packRoot = $dirs[0].FullName }
    }
    $manifest = Test-SiloDataPackFolder -PackRoot $packRoot
    if (-not $NoSafetyBackup) {
      $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
      $backup = Join-Path $Repo ".silo\backups\SILO_Data_PreImport_$stamp.zip"
      [void](New-SiloDataPack -Repo $Repo -Destination $backup -Purpose 'pre-import-safety')
      Write-Host "Safety backup: $backup" -ForegroundColor DarkGray
    }

    $includeDrafts = [bool]$manifest.includes.drafts
    $includeProfile = [bool]$manifest.includes.profile
    Clear-SiloLiveData -Repo $Repo -PreserveDrafts:(-not $includeDrafts) -PreserveProfile:(-not $includeProfile)
    $dataRoot = Join-Path $packRoot 'data'
    Copy-SiloTree -Source (Join-Path $dataRoot '_posts') -Destination (Join-Path $Repo '_posts')
    if ($includeDrafts) { Copy-SiloTree -Source (Join-Path $dataRoot '_drafts') -Destination (Join-Path $Repo '_drafts') }
    Copy-SiloTree -Source (Join-Path $dataRoot 'assets\media') -Destination (Join-Path $Repo 'assets\media')
    $spaceDst = Join-Path $Repo 'assets\media\space\catalog.json'
    $spaceDefault = Join-Path $Repo 'assets\js\space-defaults.json'
    if ((Test-Path -LiteralPath $spaceDefault -PathType Leaf) -and -not (Test-Path -LiteralPath $spaceDst -PathType Leaf)) {
      New-Item -ItemType Directory -Path (Split-Path -Parent $spaceDst) -Force | Out-Null
      Copy-Item -LiteralPath $spaceDefault -Destination $spaceDst -Force
    }
    if ($includeProfile) {
      foreach ($name in @('profile.json','public_access.json')) {
        $sourceProfile = Join-Path $dataRoot ('_data\' + $name)
        if (Test-Path -LiteralPath $sourceProfile -PathType Leaf) {
          Copy-Item -LiteralPath $sourceProfile -Destination (Join-Path $Repo ('_data\' + $name)) -Force
        } elseif ($name -eq 'public_access.json') {
          Copy-Item -LiteralPath (Join-Path $Repo 'scripts\defaults\public_access.json') -Destination (Join-Path $Repo '_data\public_access.json') -Force
        }
      }
    }
    return $manifest
  }
  finally {
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
  }
}

function Read-SiloOwnership {
  param([string]$Root)
  $path = Join-Path $Root 'silo.ownership.json'
  if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing source ownership manifest: $path" }
  $obj = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
  if ([string]$obj.schema -ne 'silo-source-ownership/v1') { throw 'Unsupported SILO source ownership schema.' }
  return $obj
}

function Copy-SiloSourceOwnedTree {
  param([string]$SourceRoot, [string]$DestinationRoot)
  $ownership = Read-SiloOwnership -Root $SourceRoot
  foreach ($dir in $ownership.source_dirs) {
    $src = Join-Path $SourceRoot ([string]$dir)
    if (-not (Test-Path -LiteralPath $src)) { continue }
    $dst = Join-Path $DestinationRoot ([string]$dir)
    if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force }
    New-Item -ItemType Directory -Path (Split-Path -Parent $dst) -Force | Out-Null
    Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force
  }
  foreach ($file in $ownership.source_files) {
    $src = Join-Path $SourceRoot ([string]$file)
    if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { continue }
    $dst = Join-Path $DestinationRoot ([string]$file)
    # Preserve configured legal identity on source-only updates.
    if ([string]$file -in @('NOTICE','_data/legal.json') -and (Test-Path -LiteralPath $dst -PathType Leaf)) { continue }
    $parent = Split-Path -Parent $dst
    if ($parent -and -not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    Copy-Item -LiteralPath $src -Destination $dst -Force
  }
  $spaceDst = Join-Path $DestinationRoot 'assets\media\space\catalog.json'
  if (-not (Test-Path -LiteralPath $spaceDst -PathType Leaf)) {
    New-Item -ItemType Directory -Path (Split-Path -Parent $spaceDst) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $SourceRoot 'assets\js\space-defaults.json') -Destination $spaceDst -Force
  }
  $publicDst = Join-Path $DestinationRoot '_data\public_access.json'
  if (-not (Test-Path -LiteralPath $publicDst -PathType Leaf)) {
    New-Item -ItemType Directory -Path (Split-Path -Parent $publicDst) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $SourceRoot 'scripts\defaults\public_access.json') -Destination $publicDst -Force
  }

}

function New-SiloCleanSourceTree {
  param([string]$Repo, [string]$DestinationRoot)
  if (Test-Path -LiteralPath $DestinationRoot) { throw 'Clean source destination already exists. Choose a new directory.' }
  New-Item -ItemType Directory -Path $DestinationRoot -Force | Out-Null
  Copy-SiloSourceOwnedTree -SourceRoot $Repo -DestinationRoot $DestinationRoot
  # This is a newly created disposable export tree, never the live repository.
  Get-ChildItem -LiteralPath $DestinationRoot -Recurse -Force -Directory | Where-Object { $_.Name -in @('__pycache__','.pytest_cache','.mypy_cache','.git','.silo') } | Sort-Object { $_.FullName.Length } -Descending | ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force }
  Get-ChildItem -LiteralPath $DestinationRoot -Recurse -Force -File | Where-Object { $_.Name -match '^\.env($|\.)' -or $_.Extension -in @('.pyc','.pyo','.db','.sqlite','.sqlite3','.log','.bak','.pem','.key','.pfx','.p12') } | Remove-Item -Force

  $defaults = Join-Path $Repo 'scripts\defaults'
  $defaultProfile = Join-Path $defaults 'profile.json'
  New-Item -ItemType Directory -Path (Join-Path $DestinationRoot '_posts') -Force | Out-Null
  New-Item -ItemType Directory -Path (Join-Path $DestinationRoot '_drafts') -Force | Out-Null
  New-Item -ItemType File -Path (Join-Path $DestinationRoot '_drafts\.gitkeep') -Force | Out-Null
  New-Item -ItemType Directory -Path (Join-Path $DestinationRoot 'assets\media') -Force | Out-Null
  New-Item -ItemType File -Path (Join-Path $DestinationRoot 'assets\media\.gitkeep') -Force | Out-Null
  New-Item -ItemType File -Path (Join-Path $DestinationRoot '_posts\.gitkeep') -Force | Out-Null
  if (Test-Path -LiteralPath $defaultProfile -PathType Leaf) {
    New-Item -ItemType Directory -Path (Join-Path $DestinationRoot '_data') -Force | Out-Null
    Copy-Item -LiteralPath $defaultProfile -Destination (Join-Path $DestinationRoot '_data\profile.json') -Force
  }
}
