param(
  [string]$Owner = 'user9b09ef105a',
  [string]$Repo = 'SILO',
  [ValidateSet('public','private')]
  [string]$Visibility = 'public',
  [switch]$Resume
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
# Separate repository boundary: never publish from inside a parent Git tree.
foreach ($gitVariable in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR')) {
  if ([Environment]::GetEnvironmentVariable($gitVariable)) { throw "Unset $gitVariable before repository setup." }
}
$ancestor = (Get-Item -LiteralPath $root).Parent
while ($null -ne $ancestor) {
  if (Test-Path -LiteralPath (Join-Path $ancestor.FullName '.git')) { throw 'Refusing setup inside a parent Git repository.' }
  $ancestor = $ancestor.Parent
}
foreach ($privateName in @('SILOBOT','SILO-BOT-PLATFORM','SILOPlatform','relay')) {
  if (Test-Path -LiteralPath (Join-Path $root $privateName)) { throw "Private or combined source must not be nested in public SILO: $privateName" }
}
& (Join-Path $PSScriptRoot 'check-founder.ps1')
$slug = "$Owner/$Repo"
if ((Split-Path -Leaf $root) -in @('SILO-dev','SILO-stage','SILO-test','SILO-records')) { throw 'Production setup is forbidden in this checkout.' }
if ($Visibility -ne 'public' -or $slug -cne 'user9b09ef105a/SILO') { throw 'Pages setup is limited to the approved public SILO repository. Never use it for development or records.' }

function Require-Command([string]$Name) {
  if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
    throw "$Name is required but was not found in PATH."
  }
}

function Invoke-Checked {
  param([string]$File, [string[]]$Arguments)
  & $File @Arguments
  if ($LASTEXITCODE -ne 0) {
    throw "Command failed ($LASTEXITCODE): $File $($Arguments -join ' ')"
  }
}
function Test-NativeSuccess {
  param(
    [string]$File,
    [string[]]$Arguments
  )

  $previous = $ErrorActionPreference

  try {
    $ErrorActionPreference = 'SilentlyContinue'
    & $File @Arguments *> $null
    return ($LASTEXITCODE -eq 0)
  }
  finally {
    $ErrorActionPreference = $previous
  }
}

Require-Command 'git'
Require-Command 'gh'
Invoke-Checked 'gh' @('auth','status')

# Resume configures an existing repository, never pushes or overwrites it.
$repoExists = Test-NativeSuccess 'gh' @('repo','view',$slug,'--json','name')
if ($Resume -and -not $repoExists) { throw 'Resume requires the existing GitHub repository.' }
if (-not $Resume -and $repoExists) { throw "GitHub repository already exists: https://github.com/$slug. Use -Resume after reviewing the current main." }
Write-Host 'Running SILO checks...' -ForegroundColor Cyan
& (Join-Path $PSScriptRoot 'check.ps1')
if ($Resume) {
  if (-not (Test-Path -LiteralPath '.git')) { throw 'Resume requires the existing local Git repository.' }
  $branch = (& git branch --show-current | Out-String).Trim()
  if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') { throw 'Resume from local main.' }
  $origin = (& git remote get-url origin | Out-String).Trim()
  $expected = @("https://github.com/$slug", "https://github.com/$slug.git", "git@github.com:$slug.git", "git@github.com:$slug")
  if ($LASTEXITCODE -ne 0 -or $origin -notin $expected) { throw 'Origin is not the selected GitHub repository.' }
  $private = (& gh repo view $slug --json isPrivate --jq '.isPrivate' | Out-String).Trim()
  $expectedPrivate = if ($Visibility -eq 'private') { 'true' } else { 'false' }
  if ($LASTEXITCODE -ne 0 -or $private -ne $expectedPrivate) { throw 'Repository visibility does not match the requested visibility.' }
  Invoke-Checked 'git' @('fetch','origin','main')
  $local = (& git rev-parse HEAD | Out-String).Trim()
  $remote = (& git rev-parse origin/main | Out-String).Trim()
  if ($LASTEXITCODE -ne 0 -or $local -ne $remote -or $local -notmatch '^[a-f0-9]{40,64}$') { throw 'Local main differs from remote main. Synchronize before resuming setup.' }
  if (@(& git status --porcelain --untracked-files=all).Count -ne 0) { throw 'Resume requires a clean working tree.' }
} else {
  if (-not (Test-Path -LiteralPath '.git')) { Invoke-Checked 'git' @('init','-b','main') }
  else {
    $branch = (& git branch --show-current | Out-String).Trim()
    if ($branch -and $branch -ne 'main') { throw "Existing Git repository is on '$branch'. Expected main." }
    if (Test-NativeSuccess 'git' @('remote','get-url','origin')) { throw 'An origin remote already exists. Inspect it before first setup.' }
    if (Test-NativeSuccess 'git' @('rev-parse','--verify','HEAD')) { throw 'Existing local Git history detected. Use a fresh clean source directory or preserve the old .git outside SILO before first setup.' }
  }
  Invoke-Checked 'git' @('config','--local','core.autocrlf','false')
  Invoke-Checked 'git' @('add','--all')
  & (Join-Path $PSScriptRoot 'assert-public-index.ps1')
  Invoke-Checked 'git' @('diff','--cached','--check')
  Invoke-Checked 'git' @('commit','-m','Initial release: SILO')
  $visibilityFlag = if ($Visibility -eq 'private') { '--private' } else { '--public' }
  Invoke-Checked 'gh' @('repo','create',$slug,$visibilityFlag,'--source',$root,'--remote','origin','--push','--description','SILO - bilingual knowledge and publishing site.')
}
$commit = (& git rev-parse HEAD | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $commit -notmatch '^[a-f0-9]{40,64}$') { throw 'Cannot identify main revision.' }

# Normal merge behavior for protected pull-request publishing.
& gh repo edit $slug `
  --enable-issues `
  --enable-wiki=false `
  --enable-projects=false `
  --enable-merge-commit=false `
  --enable-squash-merge `
  --enable-rebase-merge `
  --delete-branch-on-merge
if ($LASTEXITCODE -ne 0) {
  Write-Warning 'Some repository settings could not be applied automatically. Review Settings > General.'
}

# Enable Pages using GitHub Actions. Resume does not recreate an existing Pages configuration.
if (-not (Test-NativeSuccess 'gh' @('api',"repos/$slug/pages"))) {
  Invoke-Checked 'gh' @('api','--method','POST',"repos/$slug/pages",'-f','build_type=workflow') | Out-Null
} else {
  $pagesMode = (Invoke-Checked 'gh' @('api',"repos/$slug/pages",'--jq','.build_type') | Out-String).Trim()
  if ($pagesMode -ne 'workflow') { throw 'Set Settings > Pages > Source to GitHub Actions, then run setup with -Resume.' }
}
Write-Host 'GitHub Pages enabled.' -ForegroundColor Green
# Watch Quality for this exact revision, never an old run.
Write-Host 'Waiting for the initial Quality run...' -ForegroundColor Cyan
$qualityRun = ''
for ($i = 0; $i -lt 30; $i++) {
  $qualityRun = (& gh run list --repo $slug --workflow quality.yml --branch main --commit $commit --limit 1 --json databaseId --jq '.[0].databaseId' 2>$null | Out-String).Trim()
  if ($LASTEXITCODE -eq 0 -and $qualityRun -match '^\d+$') { break }
  if ($i -eq 5) { & gh workflow run quality.yml --repo $slug --ref main | Out-Null }
  Start-Sleep -Seconds 4
}
if ($qualityRun -notmatch '^\d+$') { throw 'No Quality run was detected for main. Inspect Actions, then run setup with -Resume.' }
& gh run watch $qualityRun --repo $slug --exit-status
if ($LASTEXITCODE -ne 0) { throw 'Initial SILO Quality run failed. Repair on a PR, merge after checks, then run setup with -Resume.' }

# Recommended single-maintainer ruleset.
$ruleset = @{
  name = 'SILO main protection'
  target = 'branch'
  enforcement = 'active'
  conditions = @{
    ref_name = @{
      include = @('~DEFAULT_BRANCH')
      exclude = @()
    }
  }
  rules = @(
    @{ type = 'deletion' },
    @{ type = 'non_fast_forward' },
    @{ type = 'required_linear_history' },
    @{
      type = 'pull_request'
      parameters = @{
        allowed_merge_methods = @('squash','rebase')
        dismiss_stale_reviews_on_push = $false
        require_code_owner_review = $false
        require_last_push_approval = $false
        required_approving_review_count = 0
        required_review_thread_resolution = $true
      }
    },
    @{
      type = 'required_status_checks'
      parameters = @{
        do_not_enforce_on_create = $true
        required_status_checks = @(@{ context = 'Quality' })
        strict_required_status_checks_policy = $true
      }
    }
  )
}

# Never overwrite a customized existing ruleset automatically.
$rulesetsJson = (& gh api "repos/$slug/rulesets" --paginate --slurp | Out-String)
if ($LASTEXITCODE -ne 0) { throw 'Could not inspect repository rulesets.' }
$ids = @($rulesetsJson | ConvertFrom-Json | ForEach-Object { $_ } | ForEach-Object { $_ } | Where-Object { $_.name -eq 'SILO main protection' } | ForEach-Object { $_.id })
if ($LASTEXITCODE -ne 0) { throw 'Could not inspect repository rulesets. Resume after checking access.' }
if ($ids.Count -gt 1) { throw 'Multiple SILO rulesets found. Review Settings > Rules > Rulesets.' }
if ($ids.Count -eq 1) {
  $existing = (& gh api "repos/$slug/rulesets/$($ids[0])" | Out-String) | ConvertFrom-Json
  if ($LASTEXITCODE -ne 0 -or $existing.enforcement -ne 'active') { throw 'Existing SILO ruleset is not active. Review it in GitHub Settings.' }
  $types = @($existing.rules | ForEach-Object { $_.type })
  $status = @($existing.rules | Where-Object { $_.type -eq 'required_status_checks' })
  if (@(@('deletion','non_fast_forward','required_linear_history','pull_request','required_status_checks') | Where-Object { $_ -notin $types }).Count -gt 0 -or $status.Count -ne 1 -or -not $status[0].parameters.strict_required_status_checks_policy -or 'Quality' -notin @($status[0].parameters.required_status_checks | ForEach-Object { $_.context })) { throw 'Existing SILO ruleset differs from the current protection requirements. Review it in GitHub Settings; require Quality and up-to-date branches.' }
  Write-Host 'Existing protected-main ruleset verified. Review its scope and bypass actors in Settings.' -ForegroundColor Green
} else {
  $temp = Join-Path $env:TEMP ("silo-ruleset-{0}.json" -f [guid]::NewGuid().ToString('N'))
  try {
    $json = $ruleset | ConvertTo-Json -Depth 10
    [System.IO.File]::WriteAllText($temp, $json, (New-Object System.Text.UTF8Encoding($false)))
    Invoke-Checked 'gh' @('api','--method','POST',"repos/$slug/rulesets",'--input',$temp) | Out-Null
    Write-Host 'Protected main ruleset created.' -ForegroundColor Green
  } finally { Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue }
}
# Trigger Pages for the current main if initial push occurred before Pages was enabled.
Invoke-Checked 'gh' @('workflow','run','pages.yml','--repo',$slug,'--ref','main') | Out-Null

Write-Host ''
Write-Host 'SILO setup complete.' -ForegroundColor Green
Write-Host "Repository: https://github.com/$slug"
if ($Visibility -eq 'public') {
  Write-Host "Pages:      https://$Owner.github.io/$Repo/"
}
Write-Host ''
Write-Host 'Normal workflow:'
Write-Host '  Start Desk, create/save, build release, inspect preview, Execute approved release.'
Write-Host '  Inspect GitHub Actions and the live revision before declaring initial deployment complete.'
