$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo

foreach ($obsolete in @('licensing/TRADEMARKS.md','assets/brand/provenance.json','docs/brand-assets-manifest.json')) {
  if (Test-Path -LiteralPath (Join-Path $repo $obsolete)) { throw "Obsolete brand record: $obsolete" }
}
$required = @(
  'assets/brand/silo-banner-960.webp',
  'assets/js/theme-artwork.js',
  'assets/css/theme-artwork.css',
  'desk/static/theme-artwork-studio.js',
  'desk/lifecycle.py',
  'desk/test_lifecycle.py',
  'desk/static/lifecycle-studio.js',
  '_includes/theme-artwork-config.html',
  'scripts/test-theme-artwork.js',
  'assets/brand/themes/forest/silo-banner.webp',
  'assets/brand/themes/light/silo-banner.webp',
  'scripts/test-foundation.rb',
  'scripts/audit-staging.rb',
  '_config.yml',
  '_data/taxonomy.yml',
  '_data/public_access.json',
  'desk/test_execute_review.py',
  'scripts/release-preview.ps1',
  'scripts/assert-public-index.ps1',
  'scripts/build-release-preview.sh',
  'public-access.json',
  'release.json',
  'out-of-the-box.html',
  'brand.html',
  'klaus-index.json',
  'intelligence-chat.md',
  'assets/brand/klaus.svg',
  'assets/brand/panel-ask-cube.png',
  'assets/js/klaus.js',
  'scripts/test-klaus.js',
  'docs/UPGRADE_146.md',
  'scripts/sync-public-source.ps1',
  'scripts/defaults/public_access.json',
  'desk/public_studio.py',
  'desk/test_public_studio.py',
  'scripts/test-public-runtime.js',
  'desk/static/public-studio.js',
  'assets/js/public-runtime.js',
  'index.md',
  'library.md',
  'assets/brand/panel-knowledge-hub.webp',
  'domains.md',
  'assets/css/main.css',
  'assets/js/site.js',
  'assets/js/brand-preview.js',
  'assets/brand/silo-brand-master.webp',
  'assets/brand/silo-brand-master.png',
  'assets/brand/silo-banner-wide.webp',
  'assets/brand/silo-banner-ultrawide.webp',
  'assets/brand/silo-banner-exact.webp',
  'assets/brand/silo-banner-legacy.webp',
  'assets/brand/silo-profile-full.webp',
  'assets/brand/favicon.ico',
  'assets/brand/silo-icon-32.png',
  'assets/brand/silo-icon-180.png',
  'assets/brand/silo-icon-192.png',
  'assets/brand/silo-icon-512.png',
  'assets/js/audio.js',
  'assets/css/audio.css',
  '_includes/audio.html',
  'desk/soundtrack.py',
  'desk/test_soundtrack.py',
  'desk/local_changes.py',
  'desk/test_local_changes.py',
  'desk/deskapp/local_recovery.py',
  'desk/static/local-changes.js',
  'docs/LOCAL_CHANGES.md',
  'assets/js/intelligence.js',
  'assets/brand/silo-banner.webp',
  'assets/brand/silo-profile.webp',
  'assets/brand/silo-social-card.jpg',
  '.github/workflows/pages.yml',
  'feed-en.xml',
  'feed-fa.xml',
  'silo.version.json',
  'silo.ownership.json',
  'LICENSE',
  'NOTICE',
  '_data/legal.json',
  'licensing/README.md',
  'THIRD_PARTY_NOTICES.md',
  'scripts/check-founder.ps1',
  'scripts/set-founder.ps1',
  'CONTRIBUTING.md',
  'docs/PUBLISHING.md',
  'docs/DOMAINS.md',
  '.github/PULL_REQUEST_TEMPLATE.md',
  '.github/workflows/quality.yml',
  '.github/ISSUE_TEMPLATE/bug_report.yml',
  '.github/ISSUE_TEMPLATE/feature_request.yml',
  '.github/ISSUE_TEMPLATE/knowledge_contribution.yml',
  '.github/ISSUE_TEMPLATE/config.yml',
  '_data/profile.json',
  '_plugins/silo_seo.rb',
  '_layouts/space-entry.html',
  'scripts/test-seo-rules.rb',
  'scripts/audit-seo.rb',
  'scripts/defaults/profile.json',
  'scripts/data-common.ps1',
  'scripts/backup-data.ps1',
  'scripts/export-data.ps1',
  'scripts/import-data.ps1',
  'scripts/restore-data.ps1',
  'scripts/create-clean-source.ps1',
  'scripts/new-upgrade-workspace.ps1',
  'scripts/apply-source-update.ps1',
  'scripts/data-status.ps1',
  'scripts/verify-data-pack.ps1',
  'scripts/init-profile.ps1',
  'scripts/performance-report.ps1',
  'scripts/new-content.ps1',
  'scripts/import-content-pack.ps1',
  'scripts/list-domains.ps1',
  'scripts/domain-status.ps1',
  'scripts/new-domain-content.ps1',
  'scripts/new-domain.ps1',
  'scripts/publish-draft.ps1',
  'scripts/publish.ps1',
  'scripts/setup-github.ps1',
  'scripts/docker-preview-common.ps1',
  'scripts/preview.ps1',
  'scripts/preview-stop.ps1',
  'scripts/preview-logs.ps1',
  'scripts/prepublish-local.ps1',
  'scripts/review-publish.ps1',
  'scripts/desk.ps1',
  'scripts/desk-stop.ps1',
  'scripts/desk-logs.ps1',
  'scripts/desk-agent.ps1',
  'scripts/desk-cancel-pr.ps1',
  'desk/Dockerfile',
  'desk/manage.py',
  'desk/requirements.txt',
  'desk/core.py',
  'desk/silodesk/__init__.py',
  'desk/silodesk/settings.py',
  'desk/silodesk/urls.py',
  'desk/silodesk/asgi.py',
  'desk/silodesk/celery.py',
  'desk/silodesk/jinja2.py',
  'desk/deskapp/__init__.py',
  'desk/deskapp/apps.py',
  'desk/deskapp/i18n.py',
  'desk/deskapp/middleware.py',
  'desk/deskapp/urls.py',
  'desk/deskapp/views.py',
  'desk/deskapp/tasks.py',
  'desk/deskapp/consumers.py',
  'desk/deskapp/routing.py',
  'desk/deskapp/agent_bridge.py',
  'desk/templates/desk/index.jinja2',
  'desk/static/desk.css',
  'desk/static/desk.js',
  'start-desk.cmd',
  'stop-desk.cmd',
  'Dockerfile.preview',
  'scripts/test-ruby-runtime.rb',
  'compose.preview.yml',
  'compose.staging.yml',
  '_config.staging.yml',
  'assets/js/static-ui.js',
  'assets/css/static-panels.css',
  'second-brain.md',
  'graph.json',
  'utilities.md',
  'cooperate.md',
  'requests.md',
  'terminal.md',
  'space.md',
  'desk/space_studio.py',
  'desk/static/space-studio.js',
  'assets/js/space.js',
  'assets/css/space.css',
  'assets/js/space-defaults.json',
  'assets/js/correspondence-defaults.json',
  'desk/correspondence-defaults.json',
  'scripts/migrate-signal-defaults.ps1',
  'scripts/defaults/legacy-space-1.44.json',
  'docs/UPGRADE_145.md',
  'desk/test_space_studio.py',
  'docs/SPACE.md',
  'scripts/test-space.js',
  '_includes/contact-cards.html',
  'assets/css/connect.css',
  'assets/js/connect.js',
  'assets/js/terminal.js',
  'scripts/test-connect-terminal.js',
  'assets/brand/panel-collaboration.webp',
  'assets/brand/panel-questions-v2.webp',
  'assets/js/second-brain.js',
  'assets/js/utilities.js',
  'assets/js/cognition.js',
  'assets/js/occasions.js',
  'assets/js/experiences.js',
  'assets/js/retro.js',
  'scripts/test-retro.js',
  'assets/css/retro.css',
  'assets/css/toolkit-experiences.css',
  'scripts/test-toolkit-experiences.js',
  'assets/css/experience.css',
  'assets/brand/panel-graph.webp',
  '_includes/workspace-switch.html',
  'assets/brand/panel-utilities-concept.webp',
  '.dockerignore'
)

foreach ($path in $required) {
  $fullPath = Join-Path $repo $path
  if (-not (Test-Path -LiteralPath $fullPath)) {
    throw "Missing required file: $path"
  }
}


# Reject indexed Liquid include arguments before Jekyll startup.
$liquidFiles = @(Get-ChildItem -LiteralPath (Join-Path $repo '_layouts'), (Join-Path $repo '_includes') -Recurse -File)
foreach ($file in $liquidFiles) {
  $text = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
  foreach ($tag in [regex]::Matches($text, '(?s)\{%[- ]*include\s+.*?%\}')) {
    if ($tag.Value -match '\b\w+\s*=\s*[\w.]+\[') { throw "Invalid indexed Liquid include argument in $($file.FullName): $($tag.Value)" }
  }
}

# Jekyll preview dependency-lock integrity.
$previewDockerfile = Get-Content -LiteralPath (Join-Path $repo 'Dockerfile.preview') -Raw -Encoding UTF8
foreach ($token in @('bundle lock --add-checksums', 'BUNDLE_FROZEN=true bundle check', 'BUNDLE_FROZEN=true bundle exec jekyll --version')) {
  if ($previewDockerfile -notmatch [regex]::Escape($token)) { throw "SILO preview dependency-lock validation is missing: $token" }
}
$previewCompose = Get-Content -LiteralPath (Join-Path $repo 'compose.preview.yml') -Raw -Encoding UTF8
if ($previewCompose -notmatch '(?m)^\s*image:\s*silo-publishing-preview:[0-9]+\.[0-9]+\.[0-9]+\s*$') { throw 'SILO preview versioned image is missing.' }

# SILO Desk stack integrity.
$composeText = Get-Content -LiteralPath (Join-Path $repo 'compose.preview.yml') -Raw -Encoding UTF8
foreach ($token in @('redis:', 'desk-worker:', 'desk-beat:')) {
  if ($composeText -notmatch [regex]::Escape($token)) { throw "SILO Desk compose stack is missing: $token" }
}
$deskImages = @([regex]::Matches($composeText, '(?m)^\s*image:\s*(silo-publishing-desk:[0-9]+\.[0-9]+\.[0-9]+)\s*$') | ForEach-Object { $_.Groups[1].Value })
if ($deskImages.Count -ne 3 -or @($deskImages | Select-Object -Unique).Count -ne 1) { throw 'SILO Desk, worker and beat must use the same versioned image.' }
$deskRequirements = Get-Content -LiteralPath (Join-Path $repo 'desk\requirements.txt') -Raw -Encoding UTF8
foreach ($token in @('Django','Jinja2','channels','channels-redis','celery','redis','uvicorn')) {
  if ($deskRequirements -notmatch [regex]::Escape($token)) { throw "SILO Desk dependency is missing: $token" }
}
$deskTemplate = Get-Content -LiteralPath (Join-Path $repo 'desk\templates\desk\index.jinja2') -Raw -Encoding UTF8
if ($deskTemplate -notmatch 'dir="\{\{ direction \}\}"') { throw 'SILO Desk bilingual RTL/LTR template support is missing.' }
$deskJs = Get-Content -LiteralPath (Join-Path $repo 'desk\static\desk.js') -Raw -Encoding UTF8
if ($deskJs -notmatch 'const rootOf=') { throw 'SILO Desk resilient DOM root helper is missing.' }
if ($deskJs -match 'setInterval\(\(\)=>loadBootstrap') { throw 'SILO Desk must not run heavy periodic bootstrap polling.' }
if ($composeText -notmatch 'SILO_DESK_DATA_ROOT') { throw 'SILO Desk isolated runtime volume is missing.' }
if ($composeText -notmatch 'SILO_DESK_AGENT_TOKEN') { throw 'SILO Desk authenticated host-agent bridge is missing.' }
$deskCore = Get-Content -LiteralPath (Join-Path $repo 'desk\core.py') -Raw -Encoding UTF8
foreach ($token in @('list_workspace_entries', 'workspace_to_entry', '_hydrate_preview_metadata')) {
  if ($deskCore -notmatch [regex]::Escape($token)) { throw "SILO Desk unified workspace lifecycle is missing: $token" }
}
foreach ($token in @('data-preview-workspace', 'data-edit-workspace', 'data-delete-workspace', 'data-publish-workspace')) {
  if ($deskJs -notmatch [regex]::Escape($token)) { throw "SILO Desk workspace action is missing: $token" }
}

# License integrity.
$licenseText = Get-Content -LiteralPath (Join-Path $repo 'LICENSE') -Raw -Encoding UTF8
$normalizedLicense = $licenseText.Replace("`r`n", "`n").Trim()
$sha = [Security.Cryptography.SHA256]::Create()
try { $digest = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($normalizedLicense))).Replace('-', '').ToLowerInvariant() } finally { $sha.Dispose() }
if ($digest -ne 'e533eac09e39c2ba16fe1ee4a905aa23153d1740a0709c3c8df4c45520f21179') {
  throw 'LICENSE differs from the bundled PolyForm Noncommercial 1.0.0 text.'
}
if ((Get-Content -LiteralPath (Join-Path $repo '_config.yml') -Raw -Encoding UTF8) -notmatch 'PolyForm-Noncommercial-1\.0\.0') { throw 'Incorrect project license metadata.' }

# Front-end performance budgets protect SILO from accidental source bloat.
$performanceBudgets = @{
  'assets/css/main.css' = 100KB
  'assets/js/site.js' = 55KB
  'assets/js/intelligence.js' = 30KB
  'assets/brand/silo-banner.webp' = 260KB
  'assets/brand/silo-banner-960.webp' = 80KB
}
foreach ($relative in $performanceBudgets.Keys) {
  $asset = Get-Item -LiteralPath (Join-Path $repo $relative)
  if ($asset.Length -gt $performanceBudgets[$relative]) {
    throw ('Performance budget exceeded: {0} is {1:N1} KB (budget {2:N1} KB).' -f $relative, ($asset.Length / 1KB), ($performanceBudgets[$relative] / 1KB))
  }
}

# Parse every PowerShell helper before doing any publishing checks. This catches
# Windows PowerShell 5.1 syntax problems without executing the helper scripts.
$scriptFiles = @(Get-ChildItem -LiteralPath (Join-Path $repo 'scripts') -Filter '*.ps1' -File)
foreach ($scriptFile in $scriptFiles) {
  $scriptBytes = [System.IO.File]::ReadAllBytes($scriptFile.FullName)
  $hasUtf8Bom = (
    $scriptBytes.Length -ge 3 -and
    $scriptBytes[0] -eq 0xEF -and
    $scriptBytes[1] -eq 0xBB -and
    $scriptBytes[2] -eq 0xBF
  )
  $hasNonAscii = $false
  foreach ($scriptByte in $scriptBytes) {
    if ($scriptByte -gt 0x7F) {
      $hasNonAscii = $true
      break
    }
  }
  if ($hasNonAscii -and -not $hasUtf8Bom) {
    throw ('PowerShell encoding validation failed for {0}: non-ASCII content requires a UTF-8 BOM for Windows PowerShell 5.1 compatibility.' -f $scriptFile.Name)
  }

  $tokens = $null
  $parseErrors = $null
  [void][System.Management.Automation.Language.Parser]::ParseFile(
    $scriptFile.FullName,
    [ref]$tokens,
    [ref]$parseErrors
  )
  if ($parseErrors -and $parseErrors.Count -gt 0) {
    $details = ($parseErrors | ForEach-Object {
      '{0}:{1}:{2} {3}' -f $scriptFile.Name, $_.Extent.StartLineNumber, $_.Extent.StartColumnNumber, $_.Message
    }) -join "`n"
    throw "PowerShell syntax validation failed:`n$details"
  }
}

& (Join-Path $PSScriptRoot 'check-founder.ps1')
if (Test-Path -LiteralPath '.git') {
  & (Join-Path $PSScriptRoot 'assert-public-index.ps1') -Repo $repo
  $paths = @(git ls-files --cached --others --exclude-standard)
  if ($LASTEXITCODE -ne 0) {
    throw 'Could not enumerate Git publishable files.'
  }

  $allFiles = @(
    foreach ($path in $paths) {
      $candidate = Join-Path $repo $path
      if (Test-Path -LiteralPath $candidate -PathType Leaf) {
        Get-Item -LiteralPath $candidate -Force
      }
    }
  )
}
else {
  $allFiles = @(
    Get-ChildItem -Path $repo -Recurse -Force -File |
      Where-Object {
        ($_.FullName -notmatch '[\\/]\.git[\\/]') -and
        ($_.FullName -notmatch '[\\/]_drafts[\\/]') -and
        ($_.FullName -notmatch '[\\/]_site[\\/]') -and
        ($_.FullName -notmatch '[\\/]vendor[\\/]') -and
        ($_.FullName -notmatch '[\\/]\.silo[\\/]')
      }
  )
}

$forbiddenNames = @('.env', 'id_rsa', 'id_ed25519', 'credentials.json')
$forbiddenExtensions = @('.pem', '.key', '.p12', '.pfx')
$bad = @(
  $allFiles | Where-Object {
    ($forbiddenNames -contains $_.Name) -or ($_.Name -match '^\.env\.') -or ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
    ($forbiddenExtensions -contains $_.Extension.ToLowerInvariant())
  }
)
if ($bad.Count -gt 0) {
  throw "Potential secret/private-key files found. Remove them before publishing:`n$(($bad.FullName) -join "`n")"
}

$large = @($allFiles | Where-Object { $_.Length -gt 50MB })
if ($large.Count -gt 0) {
  $details = ($large | ForEach-Object {
    "{0} ({1:N1} MB)" -f $_.FullName, ($_.Length / 1MB)
  }) -join "`n"
  throw "SILO caps local publishable files at 50 MB for long-term Pages health. Use external media hosting:`n$details"
}

$warn = @($allFiles | Where-Object { $_.Length -gt 10MB })
if ($warn.Count -gt 0) {
  $details = ($warn | ForEach-Object {
    "{0} ({1:N1} MB)" -f $_.FullName, ($_.Length / 1MB)
  }) -join "`n"
  Write-Warning "Large local files detected (>10 MB):`n$details"
}

$soundtrackRoot = Join-Path $repo 'assets/media/soundtrack'
if (Test-Path -LiteralPath $soundtrackRoot) {
  $tracks = @(Get-ChildItem -LiteralPath $soundtrackRoot -Force | Where-Object { $_.Name -ne '.gitkeep' })
  if ($tracks.Count -gt 5) { throw 'Soundscape accepts at most five MP3 tracks.' }
  foreach ($track in $tracks) {
    if ($track.PSIsContainer -or ($track.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $track.Name -cnotmatch '^[a-z0-9][a-z0-9_-]{0,79}\.mp3$' -or $track.Length -lt 4 -or $track.Length -gt 20MB) { throw "Invalid soundtrack entry: $($track.Name). Use a lowercase MP3 name, 20 MiB maximum." }
  }
}

# Space public media is separate from knowledge posts and the soundtrack.
$spaceRoot = Join-Path $repo 'assets/media/space'
if (Test-Path -LiteralPath $spaceRoot) {
  $spaceItem = Get-Item -LiteralPath $spaceRoot -Force
  if (-not $spaceItem.PSIsContainer -or ($spaceItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unsafe Space directory.' }
  $spaceFiles = @(Get-ChildItem -LiteralPath $spaceRoot -Force | Where-Object { $_.Name -notin @('catalog.json','.gitkeep') })
  if ($spaceFiles.Count -gt 2000) { throw 'Space media file limit exceeded.' }
  foreach ($file in $spaceFiles) {
    if ($file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $file.Name -cnotmatch '^[a-f0-9]{32}\.(png|jpe?g|gif|webp|mp4|webm|mp3|ogg|wav|m4a|pdf)$' -or $file.Length -lt 1 -or $file.Length -gt 20MB) { throw "Invalid Space media: $($file.Name)" }
  }
  $spaceBytes = ($spaceFiles | Measure-Object Length -Sum).Sum
  if ($spaceBytes -gt 500MB) { throw 'Space media exceeds 500 MiB.' }
  $catalog = Join-Path $spaceRoot 'catalog.json'
  if (Test-Path -LiteralPath $catalog) {
    $catalogItem = Get-Item -LiteralPath $catalog -Force
    if ($catalogItem.PSIsContainer -or ($catalogItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $catalogItem.Length -gt 8MB) { throw 'Invalid Space catalog file.' }
    $spaceData = Get-Content -LiteralPath $catalog -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($spaceData.version -ne 1 -or $null -eq $spaceData.PSObject.Properties['categories'] -or $null -eq $spaceData.PSObject.Properties['channels'] -or $null -eq $spaceData.PSObject.Properties['posts']) { throw 'Invalid Space catalog schema.' }
    $referenced = @{}
    foreach ($post in $spaceData.posts) {
      foreach ($name in $post.media) {
        if ($name -cnotmatch '^[a-f0-9]{32}\.(png|jpe?g|gif|webp|mp4|webm|mp3|ogg|wav|m4a|pdf)$' -or -not (Test-Path -LiteralPath (Join-Path $spaceRoot $name) -PathType Leaf)) { throw "Missing or invalid Space attachment: $name" }
        $referenced[$name] = $true
      }
    }
    $unused = @($spaceFiles | Where-Object { -not $referenced.ContainsKey($_.Name) })
    if ($unused.Count -gt 0) { Write-Warning "Space has $($unused.Count) unattached media files. They are public-source files; review them before publishing." }
  } elseif ($spaceFiles.Count -gt 0) { Write-Warning 'Space media has no saved catalog; review all files before publishing.' }
}

$mediaRoot = Join-Path $repo 'assets/media'
$mediaFiles = @(Get-ChildItem -LiteralPath $mediaRoot -Recurse -File -ErrorAction SilentlyContinue)
$mediaBytes = ($mediaFiles | Measure-Object Length -Sum).Sum
if ($null -eq $mediaBytes) { $mediaBytes = 0 }
if ($mediaBytes -gt 500MB) {
  Write-Warning ("Local media is {0:N1} MB. Start moving large/frequent audio and video to external hosting." -f ($mediaBytes / 1MB))
}

$textExtensions = @('.md','.html','.yml','.yaml','.json','.txt','.js','.css','.ps1','.py')
foreach ($file in ($allFiles | Where-Object {
  ($_.Length -lt 2MB) -and ($textExtensions -contains $_.Extension.ToLowerInvariant())
})) {
  $text = Get-Content -LiteralPath $file.FullName -Raw -ErrorAction SilentlyContinue
  if ($text -match '-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----') {
    throw "Private-key material detected: $($file.FullName)"
  }
}

$langs = @('en','fa')
$mediaTypes = @('text','image','audio','video','document','link','mixed')
$siloIdPattern = '^[a-z0-9][a-z0-9-]*$'
$taxonomyPathPattern = '^[a-z0-9][a-z0-9-]*(/[a-z0-9][a-z0-9-]*)*$'

$posts = @(Get-ChildItem -LiteralPath (Join-Path $repo '_posts') -Filter '*.md' -File)
foreach ($post in $posts) {
  $text = Get-Content -LiteralPath $post.FullName -Raw -Encoding UTF8
  if (-not $text.StartsWith('---')) {
    throw "Missing front matter: $($post.Name)"
  }

  foreach ($field in @('title','kind','lang','domain','nature','media_type')) {
    if ($text -notmatch "(?m)^${field}:\s*.+$") {
      throw ('Missing required front-matter field "{0}" in {1}' -f $field, $post.Name)
    }
  }

  if ($text -match '(?m)^lang:\s*(\S+)') {
    $value = $Matches[1].Trim()
    if ($langs -notcontains $value) {
      throw "Unsupported lang '$value' in $($post.Name)"
    }
  }
  if ($text -match '(?m)^kind:\s*(\S+)') {
    $value = $Matches[1].Trim()
    if ($value -notmatch $siloIdPattern) {
      throw "Invalid kind '$value' in $($post.Name). Use lowercase letters, numbers, and hyphens."
    }
  }
  if ($text -match '(?m)^domain:\s*(\S+)') {
    $value = $Matches[1].Trim()
    if ($value -notmatch $siloIdPattern) {
      throw "Invalid domain '$value' in $($post.Name)."
    }
  }
  if ($text -match '(?m)^nature:\s*(\S+)') {
    $value = $Matches[1].Trim()
    if ($value -notmatch $siloIdPattern) {
      throw "Invalid nature '$value' in $($post.Name)."
    }
  }
  if ($text -match '(?m)^media_type:\s*(\S+)') {
    $value = $Matches[1].Trim()
    if ($mediaTypes -notcontains $value) {
      throw "Unsupported media_type '$value' in $($post.Name)."
    }
  }
}

# Validate optional hierarchy/graph metadata across published entries.
$contentIndex = @{}
$postTextIndex = @{}
foreach ($post in $posts) {
  $text = Get-Content -LiteralPath $post.FullName -Raw -Encoding UTF8
  $postTextIndex[$post.FullName] = $text

  if ($text -match '(?m)^content_id:\s*["'']?([^"''\r\n]+)') {
    $contentId = $Matches[1].Trim()
    if ($contentId -notmatch $siloIdPattern) {
      throw "Invalid content_id '$contentId' in $($post.Name)."
    }
    if ($contentIndex.ContainsKey($contentId)) {
      throw "Duplicate content_id '$contentId' in $($post.Name) and $($contentIndex[$contentId].Name)."
    }
    $contentIndex[$contentId] = $post
  }

  if ($text -match '(?m)^taxonomy_path:\s*["'']?([^"''\r\n]+)') {
    $taxonomyPath = $Matches[1].Trim()
    if ($taxonomyPath -notmatch $taxonomyPathPattern) {
      throw "Invalid taxonomy_path '$taxonomyPath' in $($post.Name). Use slash-separated SILO ids."
    }
  }

  foreach ($field in @('parent_id','series')) {
    $pattern = ('(?m)^{0}:\s*["'']?([^"''\r\n]+)' -f [regex]::Escape($field))
    if ($text -match $pattern) {
      $value = $Matches[1].Trim()
      if ($value -and ($value -notmatch $siloIdPattern)) {
        throw "Invalid ${field} '$value' in $($post.Name)."
      }
    }
  }
}

foreach ($post in $posts) {
  $text = $postTextIndex[$post.FullName]
  if ($text -match '(?m)^parent_id:\s*["'']?([^"''\r\n]+)') {
    $parentId = $Matches[1].Trim()
    if ($parentId -and (-not $contentIndex.ContainsKey($parentId))) {
      throw "Missing parent_id '$parentId' referenced by $($post.Name)."
    }
  }

  if ($text -match '(?m)^related_ids:\s*\[(.*)\]\s*$') {
    $rawRelated = $Matches[1]
    $matches = [regex]::Matches($rawRelated, '["'']([^"'']+)["'']')
    foreach ($match in $matches) {
      $relatedId = $match.Groups[1].Value.Trim()
      if (-not $contentIndex.ContainsKey($relatedId)) {
        throw "Missing related content_id '$relatedId' referenced by $($post.Name)."
      }
    }
  }
}

foreach ($jsonPath in @('silo.version.json','silo.ownership.json','_data/profile.json','_data/public_access.json','scripts/defaults/profile.json','scripts/defaults/public_access.json')) {
  try {
    $null = Get-Content -LiteralPath (Join-Path $repo $jsonPath) -Raw -Encoding UTF8 | ConvertFrom-Json
  }
  catch {
    throw "Invalid JSON file: $jsonPath"
  }
}

# Catch stale release templates before the Jekyll integration run.
$declaredVersion = (Get-Content -LiteralPath (Join-Path $repo 'silo.version.json') -Raw -Encoding UTF8 | ConvertFrom-Json).version
$releaseTemplate = Get-Content -LiteralPath (Join-Path $repo 'release.json') -Raw -Encoding UTF8
$releaseMatch = [regex]::Match($releaseTemplate, '"release"\s*:\s*"([^"\r\n]+)"')
if (-not $releaseMatch.Success -or $releaseMatch.Groups[1].Value -cne $declaredVersion) {
  throw 'Release identity mismatch between silo.version.json and release.json.'
}

if (Test-Path -LiteralPath (Join-Path $repo '.silo-workspace.json')) {
  Write-Warning 'This is a SILO upgrade/sample workspace. Publishing is intentionally disabled here.'
}

Write-Host 'SILO checks passed.' -ForegroundColor Green
Write-Host "Published entries: $($posts.Count)" -ForegroundColor DarkGray
Write-Host ("Local media: {0:N1} MB across {1} files" -f ($mediaBytes / 1MB), $mediaFiles.Count) -ForegroundColor DarkGray
Write-Host "Publishable files checked: $($allFiles.Count)" -ForegroundColor DarkGray
