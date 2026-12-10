param(
  [string]$BaseUrl = '/SILO',
  [switch]$SkipDockerBuild
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
. (Join-Path $PSScriptRoot 'docker-preview-common.ps1')

Write-Host 'SILO local pre-publish gate' -ForegroundColor Cyan
Write-Host ''

# 1. SILO source/content checks run on the host with the PowerShell already in Windows.
& (Join-Path $PSScriptRoot 'check.ps1')

# 2. Build the same Jekyll version and Ruby major/minor used by CI, inside Docker.
Assert-SiloDocker
if ([string]::IsNullOrWhiteSpace($BaseUrl)) { $BaseUrl = '' }
elseif (-not $BaseUrl.StartsWith('/')) { throw 'BaseUrl must be empty or start with /.' }
if ($BaseUrl.Length -gt 1) { $BaseUrl = $BaseUrl.TrimEnd('/') }

$env:SILO_PREVIEW_BASEURL = $BaseUrl
$compose = Get-SiloPreviewComposeArgs -Repo $repo

if (-not $SkipDockerBuild) {
  Invoke-SiloDockerChecked ($compose + @('build','preview'))
}

Invoke-SiloDockerChecked ($compose + @('run','--rm','--no-deps','preview','bundle','exec','ruby','/opt/silo/test-ruby-runtime.rb'))
Invoke-SiloDockerChecked ($compose + @('run','--rm','--no-deps','preview','bundle','exec','ruby','/workspace/scripts/test-profile-readme.rb'))
Invoke-SiloDockerChecked ($compose + @('run','--rm','--no-deps','preview','bundle','exec','ruby','/workspace/scripts/test-site-build.rb'))

$buildCommand = @(
  'run','--rm','--no-deps',
  '-e','JEKYLL_ENV=production',
  'preview',
  'bash','-lc',
  ('bundle exec jekyll build --source /workspace --config /workspace/_config.yml,/workspace/_config.preview.yml --strict_front_matter --disable-disk-cache --baseurl "{0}" --destination /tmp/silo-site && bundle exec ruby /workspace/scripts/audit-seo.rb /tmp/silo-site "{0}"' -f $BaseUrl)
)
Invoke-SiloDockerChecked ($compose + $buildCommand)

# 3. Show exactly what Git currently sees. Nothing is staged or published here.
Write-Host ''
Write-Host 'Git status:' -ForegroundColor Cyan
& git status --short --untracked-files=all
if ($LASTEXITCODE -ne 0) { throw 'git status failed.' }

Write-Host ''
Write-Host 'Files that git add --all would stage:' -ForegroundColor Cyan
& git add --dry-run --all
if ($LASTEXITCODE -ne 0) { throw 'git add --dry-run failed.' }

Write-Host ''
Write-Host 'Diff summary:' -ForegroundColor Cyan
& git diff --stat
if ($LASTEXITCODE -ne 0) { throw 'git diff --stat failed.' }

Write-Host ''
Write-Host 'SILO local pre-publish gate passed.' -ForegroundColor Green
Write-Host 'No commit, push, pull request, merge, or Pages deployment was performed.' -ForegroundColor DarkGray
Write-Host 'Review the files/content one final time before running publish.ps1.' -ForegroundColor DarkGray
