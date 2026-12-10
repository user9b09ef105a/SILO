param(
  [Parameter(Mandatory = $true)]
  [string]$Message,

  [string]$BaseBranch = 'main',
  [string]$Remote = 'origin',
  [string]$Branch = '',
  [ValidateSet('rebase','squash')]
  [string]$MergeMethod = 'rebase',
  [string]$PrTitle = '',
  [string]$PrBody = '',
  [switch]$NoMerge,
  [switch]$SkipPostMergeChecks
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
& (Join-Path $PSScriptRoot 'check-founder.ps1')

function Invoke-NativeChecked {
  param(
    [Parameter(Mandatory = $true)][string]$File,
    [Parameter(Mandatory = $true)][string[]]$Arguments,
    [switch]$Capture
  )

  if ($Capture) {
    $output = @(& $File @Arguments 2>&1)
    $code = $LASTEXITCODE
    if ($code -ne 0) {
      $details = ($output | ForEach-Object { "$_" }) -join "`n"
      throw ("Command failed ({0}): {1} {2}`n{3}" -f $code, $File, ($Arguments -join ' '), $details)
    }
    return (($output | ForEach-Object { "$_" }) -join "`n").Trim()
  }

  & $File @Arguments
  if ($LASTEXITCODE -ne 0) {
    throw ("Command failed ({0}): {1} {2}" -f $LASTEXITCODE, $File, ($Arguments -join ' '))
  }
}

# Private, persistent receipt: distinguish a merge from a confirmed live release.
function Write-SiloPublicationReceipt {
  param([string]$State,[string]$Commit,[string]$Base,[int]$Pr)
  if ($repository -ine 'user9b09ef105a/SILO' -or $Commit -notmatch '^[0-9a-f]{40,64}$') { return }
  $dir = Join-Path $repo '.silo\desk'
  $file = Join-Path $dir 'release-last-publication.json'
  $temp = Join-Path $dir ('publication-' + [Guid]::NewGuid().ToString('N') + '.tmp')
  try {
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    # Migrate the previous single receipt before replacing it.
    $ledger = Join-Path $dir 'publications'
    New-Item -ItemType Directory -Force -Path $ledger | Out-Null
    if (Test-Path -LiteralPath $file -PathType Leaf) {
      try {
        $previous = Get-Content -LiteralPath $file -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($previous.commit -match '^[0-9a-f]{40,64}$' -and $previous.state -in @('merged','verified')) {
          $oldPath = Join-Path $ledger ($previous.commit + '.json')
          if (-not (Test-Path -LiteralPath $oldPath)) { [IO.File]::Copy($file,$oldPath) }
        }
      } catch { Write-Warning 'Previous publication receipt could not be migrated.' }
    }
    $historical = Join-Path $ledger ($Commit + '.json')
    $now = [DateTime]::UtcNow.ToString('o')
    $mergedAt = $now
    if ($State -eq 'verified' -and (Test-Path -LiteralPath $historical -PathType Leaf)) {
      try {
        $prior = Get-Content -LiteralPath $historical -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($prior.merged_at) { $mergedAt = $prior.merged_at }
        elseif ($prior.state -eq 'merged' -and $prior.at) { $mergedAt = $prior.at }
      } catch {}
    }
    $verifiedAt = if ($State -eq 'verified') { $now } else { $null }
    $record = @{state=$State;commit=$Commit;base=$Base;pr=$Pr;message=$Message;at=$now;merged_at=$mergedAt;verified_at=$verifiedAt}
    # Persist the per-commit receipt first; retain the old latest-receipt interface.
    foreach ($target in @($historical,$file)) {
      [IO.File]::WriteAllText($temp,($record | ConvertTo-Json -Compress),(New-Object Text.UTF8Encoding($false)))
      if (Test-Path -LiteralPath $target) { [IO.File]::Replace($temp,$target,$null) }
      else { [IO.File]::Move($temp,$target) }
    }
  } catch { Write-Warning ('Publication receipt could not be saved: ' + $_.Exception.Message) }
  finally { Remove-Item -LiteralPath $temp -ErrorAction SilentlyContinue }
}

function Convert-ToBranchSlug {
  param([string]$Value)

  $slug = $Value.ToLowerInvariant() -replace '[^a-z0-9]+', '-'
  $slug = $slug -replace '^-|-$', ''
  if ([string]::IsNullOrWhiteSpace($slug)) { $slug = 'publish' }
  if ($slug.Length -gt 42) {
    $slug = $slug.Substring(0, 42) -replace '-+$', ''
  }
  return $slug
}

function Get-CurrentBranch {
  $name = Invoke-NativeChecked -File 'git' -Arguments @('branch','--show-current') -Capture
  if ([string]::IsNullOrWhiteSpace($name)) {
    throw 'Detached HEAD is not supported by SILO Publish. Switch to main or a normal content branch first.'
  }
  return $name.Trim()
}

function Wait-ForPrChecks {
  param(
    [int]$Number,
    [string]$Repository
  )

  Write-Host 'Waiting for GitHub pull-request checks...' -ForegroundColor Cyan
  $checksAppeared = $false
  for ($attempt = 0; $attempt -lt 30; $attempt++) {
    $json = Invoke-NativeChecked -File 'gh' -Arguments @(
      'pr','view',"$Number",'--repo',$Repository,'--json','statusCheckRollup'
    ) -Capture
    $state = $json | ConvertFrom-Json
    if (@($state.statusCheckRollup).Count -gt 0) {
      $checksAppeared = $true
      break
    }
    Start-Sleep -Seconds 4
  }

  if (-not $checksAppeared) {
    throw 'No pull-request checks appeared within two minutes. The PR is left open; inspect GitHub Actions before merging.'
  }

  & gh pr checks $Number --repo $Repository --watch
  if ($LASTEXITCODE -ne 0) {
    throw 'One or more pull-request checks failed. The PR is left open and was not merged.'
  }

  $json = Invoke-NativeChecked -File 'gh' -Arguments @(
    'pr','view',"$Number",'--repo',$Repository,'--json','statusCheckRollup'
  ) -Capture
  $state = $json | ConvertFrom-Json
  $quality = @($state.statusCheckRollup | Where-Object { $_.name -eq 'Quality' -and $_.workflowName -eq 'SILO Quality Gate' })
  if ($quality.Count -eq 0) {
    throw 'The required SILO Quality Gate / Quality check was not reported. The PR is left open.'
  }
  if ($quality[0].conclusion -ne 'SUCCESS') {
    throw ("SILO Quality Gate did not succeed (conclusion: {0}). The PR is left open." -f $quality[0].conclusion)
  }
}

function Wait-ForWorkflowRun {
  param(
    [string]$Repository,
    [string]$Commit,
    [string]$WorkflowName
  )

  $run = $null
  for ($attempt = 0; $attempt -lt 36; $attempt++) {
    $json = Invoke-NativeChecked -File 'gh' -Arguments @(
      'run','list','--repo',$Repository,'--commit',$Commit,'--event','push','--limit','20',
      '--json','databaseId,workflowName,status,conclusion,url'
    ) -Capture
    $runs = @($json | ConvertFrom-Json)
    $run = @($runs | Where-Object { $_.workflowName -eq $WorkflowName } | Select-Object -First 1)
    if ($run.Count -gt 0) {
      $run = $run[0]
      break
    }
    Start-Sleep -Seconds 5
  }

  if ($null -eq $run -or @($run).Count -eq 0) {
    if ($env:SILO_REVIEW_TREE) { throw "Merge succeeded but '$WorkflowName' was not confirmed. Inspect Actions before repeating." }
    Write-Warning "GitHub did not report '$WorkflowName' within three minutes. The merge succeeded; verify Actions manually."
    return
  }

  Write-Host ("Watching {0}..." -f $WorkflowName) -ForegroundColor Cyan
  & gh run watch $run.databaseId --repo $Repository --exit-status
  if ($LASTEXITCODE -ne 0) {
    throw ("The content was merged, but '{0}' failed. Inspect: {1}" -f $WorkflowName, $run.url)
  }

  Write-Host ("{0}: passed" -f $WorkflowName) -ForegroundColor Green
}

if (-not (Test-Path -LiteralPath '.git')) {
  throw 'This folder is not a Git repository.'
}
if (Test-Path -LiteralPath '.silo-workspace.json') {
  throw 'Publishing is disabled inside a SILO upgrade/sample workspace. Apply source changes back to the live repository first.'
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  throw 'Git is required but was not found in PATH.'
}
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
  throw 'GitHub CLI (gh) is required for protected publishing. Install/authenticate gh, then run SILO Publish again.'
}

# Confirm GitHub CLI authentication before changing branches or committing anything.
Invoke-NativeChecked -File 'gh' -Arguments @('auth','status') | Out-Null
$repository = Invoke-NativeChecked -File 'gh' -Arguments @('repo','view','--json','nameWithOwner','--jq','.nameWithOwner') -Capture
if ([string]::IsNullOrWhiteSpace($repository)) {
  throw 'Could not resolve the GitHub repository from the current working tree.'
}

if ($repository -ine 'user9b09ef105a/SILO') { throw 'Reviewed releases must target the SILO public repository.' }
$approvedOrigins = @('https://github.com/user9b09ef105a/SILO','https://github.com/user9b09ef105a/SILO.git','git@github.com:user9b09ef105a/SILO','git@github.com:user9b09ef105a/SILO.git')
$fetchUrl = Invoke-NativeChecked -File 'git' -Arguments @('remote','get-url',$Remote) -Capture
$pushUrl = Invoke-NativeChecked -File 'git' -Arguments @('remote','get-url','--push',$Remote) -Capture
if ($fetchUrl -notin $approvedOrigins -or $pushUrl -notin $approvedOrigins) { throw 'Fetch and push URLs must both target the approved production repository.' }
Write-Host ("SILO protected publish -> {0}" -f $repository) -ForegroundColor Cyan

# Fetch first so a publication is never based unknowingly on a stale main branch.
Invoke-NativeChecked -File 'git' -Arguments @('fetch',$Remote,'--prune')
if ($env:SILO_REVIEW_BASE -and (Invoke-NativeChecked -File 'git' -Arguments @('rev-parse',"$Remote/$BaseBranch") -Capture) -ne $env:SILO_REVIEW_BASE) { throw 'Remote main changed after review.' }
$currentBranch = Get-CurrentBranch
$createdBranch = $false

if ($currentBranch -eq $BaseBranch) {
  $workingState = Invoke-NativeChecked -File 'git' -Arguments @('status','--porcelain=v1','--untracked-files=all') -Capture
  $mainAheadText = Invoke-NativeChecked -File 'git' -Arguments @('rev-list','--count',"$Remote/$BaseBranch..HEAD") -Capture
  $mainBehindText = Invoke-NativeChecked -File 'git' -Arguments @('rev-list','--count',"HEAD..$Remote/$BaseBranch") -Capture
  $mainAhead = [int]$mainAheadText.Trim()
  $mainBehind = [int]$mainBehindText.Trim()

  if ($mainAhead -gt 0) {
    throw ("Local {0} contains {1} commit(s) not present on {2}/{0}. SILO will not guess how to reconcile protected main. Preserve/reconcile those commits first, then publish again." -f $BaseBranch, $mainAhead, $Remote)
  }

  if ($mainBehind -gt 0) {
    if ([string]::IsNullOrWhiteSpace($workingState)) {
      Write-Host ("Synchronizing {0} with {1}/{0}..." -f $BaseBranch, $Remote) -ForegroundColor DarkGray
      Invoke-NativeChecked -File 'git' -Arguments @('pull','--ff-only',$Remote,$BaseBranch)
    }
    else {
      throw ("{0} is behind {1}/{0} and the working tree has changes. Preserve your work, synchronize main, then publish again." -f $BaseBranch, $Remote)
    }
  }

  if ([string]::IsNullOrWhiteSpace($Branch)) {
    $slug = Convert-ToBranchSlug $Message
    $Branch = "content/{0}-{1}" -f (Get-Date -Format 'yyyyMMdd-HHmmss'), $slug
  }

  $existingLocal = Invoke-NativeChecked -File 'git' -Arguments @('branch','--list',$Branch) -Capture
  if (-not [string]::IsNullOrWhiteSpace($existingLocal)) {
    throw "Local branch already exists: $Branch"
  }

  Invoke-NativeChecked -File 'git' -Arguments @('switch','-c',$Branch)
  $currentBranch = $Branch
  $createdBranch = $true
  Write-Host ("Created protected publishing branch: {0}" -f $currentBranch) -ForegroundColor Green
}
elseif (-not [string]::IsNullOrWhiteSpace($Branch) -and $Branch -ne $currentBranch) {
  throw ("You are already on branch '{0}', but -Branch requested '{1}'. Switch branches or omit -Branch." -f $currentBranch, $Branch)
}

if ($currentBranch -eq $BaseBranch) {
  throw 'SILO Publish will not commit directly to the protected base branch.'
}

# Validate all tracked and untracked publishable material before staging. This
# catches secrets, oversized media, bad metadata, and source integrity problems.
& (Join-Path $PSScriptRoot 'check.ps1')
if ($LASTEXITCODE -ne 0) { throw 'SILO source checks failed.' }

Invoke-NativeChecked -File 'git' -Arguments @('add','--all')
& (Join-Path $PSScriptRoot 'assert-public-index.ps1')
Invoke-NativeChecked -File 'git' -Arguments @('diff','--cached','--check')
if ($env:SILO_REVIEW_TREE -and (Invoke-NativeChecked -File 'git' -Arguments @('write-tree') -Capture) -ne $env:SILO_REVIEW_TREE) { throw 'Staged Git tree differs from reviewed release. No push performed.' }
$staged = Invoke-NativeChecked -File 'git' -Arguments @('diff','--cached','--name-only') -Capture

if (-not [string]::IsNullOrWhiteSpace($staged)) {
  Write-Host 'Staged publication:' -ForegroundColor Cyan
  Write-Host $staged -ForegroundColor DarkGray
  Invoke-NativeChecked -File 'git' -Arguments @('commit','-m',$Message)
}

$aheadText = Invoke-NativeChecked -File 'git' -Arguments @('rev-list','--count',"$Remote/$BaseBranch..HEAD") -Capture
$ahead = 0
if (-not [int]::TryParse($aheadText.Trim(), [ref]$ahead)) {
  throw "Could not determine commits ahead of $Remote/$BaseBranch."
}

if ($ahead -lt 1) {
  Write-Host 'Nothing to publish.' -ForegroundColor Yellow
  if ($createdBranch) {
    Invoke-NativeChecked -File 'git' -Arguments @('switch',$BaseBranch)
    Invoke-NativeChecked -File 'git' -Arguments @('branch','-D',$currentBranch)
  }
  exit 0
}

# Re-run the staged/source validation after the commit so the exact branch state
# going to GitHub is known-good.
& (Join-Path $PSScriptRoot 'check.ps1')
if ($LASTEXITCODE -ne 0) { throw 'SILO checks failed after commit.' }

if ($env:SILO_REVIEW_TREE -and (Invoke-NativeChecked -File 'git' -Arguments @('rev-parse','HEAD^{tree}') -Capture) -ne $env:SILO_REVIEW_TREE) { throw 'Committed tree differs from reviewed release. No push performed.' }
Invoke-NativeChecked -File 'git' -Arguments @('push','-u',$Remote,$currentBranch)

$existingJson = Invoke-NativeChecked -File 'gh' -Arguments @(
  'pr','list','--repo',$repository,'--head',$currentBranch,'--base',$BaseBranch,
  '--state','open','--limit','1','--json','number,url'
) -Capture
$existing = @(
  $existingJson |
    ConvertFrom-Json |
    Where-Object {
      $null -ne $_ -and
      [int]$_.number -gt 0 -and
      -not [string]::IsNullOrWhiteSpace([string]$_.url)
    }
)

if ($existing.Count -gt 0) {
  $prNumber = [int]$existing[0].number
  $prUrl = [string]$existing[0].url
  Write-Host ("Using existing pull request #{0}: {1}" -f $prNumber, $prUrl) -ForegroundColor Cyan
}
else {
  if ([string]::IsNullOrWhiteSpace($PrTitle)) { $PrTitle = $Message }
  if ([string]::IsNullOrWhiteSpace($PrBody)) {
    $PrBody = @"
Automated by the SILO protected publishing workflow.

- Source branch: $currentBranch
- Local SILO checks: passed
- Required GitHub Quality Gate: must pass before merge
- Merge strategy: $MergeMethod
"@
  }

  $prUrl = Invoke-NativeChecked -File 'gh' -Arguments @(
    'pr','create','--repo',$repository,'--base',$BaseBranch,'--head',$currentBranch,
    '--title',$PrTitle,'--body',$PrBody
  ) -Capture

  $prJson = Invoke-NativeChecked -File 'gh' -Arguments @(
    'pr','view',$currentBranch,'--repo',$repository,'--json','number,url'
  ) -Capture
  $pr = $prJson | ConvertFrom-Json
  $prNumber = [int]$pr.number
  $prUrl = [string]$pr.url
  Write-Host ("Created pull request #{0}: {1}" -f $prNumber, $prUrl) -ForegroundColor Green
}

Wait-ForPrChecks -Number $prNumber -Repository $repository

if ($NoMerge) {
  Write-Host ("Quality passed. PR #{0} is ready for manual review/merge: {1}" -f $prNumber, $prUrl) -ForegroundColor Green
  exit 0
}

$publicationBase = Invoke-NativeChecked -File 'git' -Arguments @('rev-parse',"$Remote/$BaseBranch") -Capture
$mergeFlag = if ($MergeMethod -eq 'squash') { '--squash' } else { '--rebase' }
if ($env:SILO_REVIEW_TREE) {
  Invoke-NativeChecked -File 'git' -Arguments @('fetch',$Remote,'--prune')
  if ((Invoke-NativeChecked -File 'git' -Arguments @('rev-parse',"$Remote/$BaseBranch") -Capture) -ne $env:SILO_REVIEW_BASE) { throw 'Remote main changed during review. PR remains open.' }
}
$expectedHead = Invoke-NativeChecked -File 'git' -Arguments @('rev-parse','HEAD') -Capture
& gh pr merge $prNumber --repo $repository $mergeFlag --delete-branch --match-head-commit $expectedHead
if ($LASTEXITCODE -ne 0) {
  throw ("Quality passed, but repository policy did not allow an immediate merge. PR #{0} remains open: {1}" -f $prNumber, $prUrl)
}

$mergedJson = Invoke-NativeChecked -File 'gh' -Arguments @(
  'pr','view',"$prNumber",'--repo',$repository,'--json','state,mergedAt,mergeCommit,url'
) -Capture
$merged = $mergedJson | ConvertFrom-Json
if ($merged.state -ne 'MERGED') {
  throw ("GitHub did not report PR #{0} as merged. Inspect: {1}" -f $prNumber, $prUrl)
}
$mergeCommit = [string]$merged.mergeCommit.oid
Write-SiloPublicationReceipt -State merged -Commit $mergeCommit -Base $publicationBase -Pr $prNumber

Invoke-NativeChecked -File 'git' -Arguments @('switch',$BaseBranch)
Invoke-NativeChecked -File 'git' -Arguments @('fetch',$Remote)
Invoke-NativeChecked -File 'git' -Arguments @('pull','--ff-only',$Remote,$BaseBranch)

if ($env:SILO_REVIEW_TREE -and (Invoke-NativeChecked -File 'git' -Arguments @('rev-parse',"$mergeCommit^{tree}") -Capture) -ne $env:SILO_REVIEW_TREE) { throw 'Merge succeeded but merged tree differs from reviewed release. Inspect main and Actions before repeating.' }

$localBranch = Invoke-NativeChecked -File 'git' -Arguments @('branch','--list',$currentBranch) -Capture
if (-not [string]::IsNullOrWhiteSpace($localBranch)) {
  # Rebase/squash merges create a new commit SHA, so -D is intentional here.
  Invoke-NativeChecked -File 'git' -Arguments @('branch','-D',$currentBranch)
}
Invoke-NativeChecked -File 'git' -Arguments @('remote','prune',$Remote)

Write-Host ("Merged PR #{0}. Local {1} is synchronized." -f $prNumber, $BaseBranch) -ForegroundColor Green

if (-not $SkipPostMergeChecks) {
  Wait-ForWorkflowRun -Repository $repository -Commit $mergeCommit -WorkflowName 'SILO Quality Gate'
  Wait-ForWorkflowRun -Repository $repository -Commit $mergeCommit -WorkflowName 'Deploy SILO to GitHub Pages'
}

Write-Host ''
if ($env:SILO_REVIEW_TREE -and -not $SkipPostMergeChecks) {
  $verified = $false
  for ($i=0; $i -lt 20; $i++) {
    try {
      $catalog = Invoke-RestMethod -Uri ("https://user9b09ef105a.github.io/SILO/release.json?revision=" + $mergeCommit) -TimeoutSec 5
      if ($catalog.revision -eq $mergeCommit -and $catalog.tree -eq $env:SILO_REVIEW_TREE) { $verified=$true; break }
    } catch {}
    Start-Sleep -Seconds 3
  }
  if (-not $verified) { throw 'Merge succeeded; live release revision not yet confirmed. Inspect Actions and live site before repeating.' }
  Write-SiloPublicationReceipt -State verified -Commit $mergeCommit -Base $publicationBase -Pr $prNumber
  Write-Host ("Live Pages revision confirmed: {0}" -f $mergeCommit) -ForegroundColor Green
}
Write-Host 'SILO publication complete.' -ForegroundColor Green
Write-Host ("Repository: {0}" -f $repository) -ForegroundColor DarkGray
Write-Host ("Pull request: {0}" -f $prUrl) -ForegroundColor DarkGray
Write-Host ("Main commit: {0}" -f $mergeCommit) -ForegroundColor DarkGray
